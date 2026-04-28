//Threat intell test
//run wtih: npx hardhat test

const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("ThreatIntelligenceSharing", function(){ 
    let contract;
    let owner;
    let orgA;
    let orgB;
    let unregisteredUser;

    const ATTACK_PATTERN_HASH = ethers.encodeBytes32String("attackpattern_001");
    const TARGET_SECTOR_HASH = ethers.encodeBytes32String("sector_finance");
    const ATTACK_PATTERN_HASH_2 = ethers.encodeBytes32String("attackpattern_002");
    const TARGET_SECTOR_HASH_2 = ethers.encodeBytes32String("sector_health");

    const CATEGORY_DDOS = 1;
    const CATEGORY_PORT_SCAN = 2;
    const CATEGORY_UNKNOWN = 0;

    const SEVERITY = 8;
    const DETECTION_TIME = Math.floor(Date.now()/ 1000) - 3600;
    beforeEach(async function(){
        [owner, orgA, orgB, unregisteredUser] = await ethers.getSigners();
        const ContractFactory = await ethers.getContractFactory("ThreatIntelligenceSharing");
        contract = await ContractFactory.deploy();
        await contract.waitForDeployment();
    });

    //Deployment
    describe("Deployment", function(){
        it("should set the deployer as owner", async function(){
            expect(await contract.owner()).to.equal(owner.address);
        });
        it("should initialise threatCount to zero", async function(){
            expect(await contract.threatCount()).to.equal(0);
        });
        it("should initialise organisationCount to zero", async function(){
            expect(await contract.organisationCount()).to.equal(0);
        });
    });

    //organisation management
    describe("registerOrganisation", function(){
        beforeEach(async function(){
        await contract.registerOrganisation(orgA.address, "Org A");   
        });

        it("organisation count increments after registration", async function(){
            expect(await contract.organisationCount()).to.equal(1);

            await contract.registerOrganisation(orgB.address, "Org B");
            expect(await contract.organisationCount()).to.equal(2);
        });

        it("Registered Organisation is marked as registered", async function(){
            expect(await contract.isRegistered(orgA.address)).to.equal(true);
        });

        it("Non-owner cannot register an organisation", async function(){
            await expect(
                contract.connect(orgA).registerOrganisation(orgB.address, "Org B")
            ).to.be.revertedWith("ThreatIntel: caller is not owner");
        });

        it("cannot register zero address", async function(){
            await expect(
                contract.registerOrganisation(ethers.ZeroAddress, "Zero Org")
            ).to.be.revertedWith("ThreatIntel: zero address");
        });

        it("cannot register with empty name", async function(){
            await expect(
                contract.registerOrganisation(orgB.address, "")
            ).to.be.revertedWith("ThreatIntel: name cannot be empty");
        });
    });

    describe("removeOrganisation", function(){
        beforeEach(async function(){
            await contract.registerOrganisation(orgA.address, "OrgA")
        });

        it("owner can remove an organisation", async function(){
            await expect(
                contract.removeOrganisation(orgA.address)
            ).to.emit(contract,"OrganisationRemoved")
        });

        it("organisation count decrements after a removal", async function(){
            await contract.removeOrganisation(orgA.address);
            expect(await contract.organisationCount()).to.equal(0);
        });

        it("removed organisation loses access", async function(){
            await contract.removeOrganisation(orgA.address);
            expect(await contract.isRegistered(orgA.address)).to.equal(false);
        });

        it("cannot remove an unregistered organisation", async function(){
            await expect(
                contract.removeOrganisation(orgB.address)
            ).to.be.revertedWith("ThreatIntel: organisation not registered");
        });
    });

    //Share Threats
    describe("shareThreat", function(){
        const futureTime = Math.floor(Date.now() / 1000) + 86400;
        beforeEach(async function(){
            await contract.registerOrganisation(orgA.address, "Org A");
            await contract.registerOrganisation(orgB.address, "Org B");
        });

        it("Registered organisation can share a threat", async function(){
            await expect(
                contract.connect(orgA).shareThreat(
                    ATTACK_PATTERN_HASH,
                    TARGET_SECTOR_HASH,
                    CATEGORY_DDOS,
                    SEVERITY,
                    DETECTION_TIME
                )
            ).to.emit(contract, "ThreatShared");
        });

        it("unregistered address cannot share a threat", async function(){
            await expect(
                contract.connect(unregisteredUser).shareThreat(
                    ATTACK_PATTERN_HASH,
                    TARGET_SECTOR_HASH,
                    CATEGORY_DDOS,
                    SEVERITY,
                    DETECTION_TIME
                )
            ).to.be.revertedWith("ThreatIntel: caller is not a registered organisation");
        });

        it("Threat count increments after sharing", async function(){
            await contract.connect(orgA).shareThreat(
                ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                CATEGORY_DDOS, SEVERITY, DETECTION_TIME
            );
            expect(await contract.threatCount()).to.equal(1);
        });

        it("rejects zero attack pattern hash", async function(){
             await expect(
                contract.connect(orgA).shareThreat(
                    ethers.ZeroHash, TARGET_SECTOR_HASH,
                    CATEGORY_DDOS, SEVERITY, DETECTION_TIME
                )
            ).to.be.revertedWith("ThreatIntel: invalid attack pattern hash");
        });

        it("rejects zero target sector hash", async function(){
            await expect(
                contract.connect(orgA).shareThreat(
                    ATTACK_PATTERN_HASH, ethers.ZeroHash,
                    CATEGORY_DDOS, SEVERITY, DETECTION_TIME
                )
            ).to.be.revertedWith("ThreatIntel: invalid target sector hash");
        });

        it("rejects severity score of 0", async function(){
            await expect(
                contract.connect(orgA).shareThreat(
                    ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                    CATEGORY_DDOS, 0, DETECTION_TIME
                )
            ).to.be.revertedWith("ThreatIntel: severity must be between 1-10");
        });

        it("rejects severity above 10", async function(){
            await expect(
                contract.connect(orgA).shareThreat(
                    ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                    CATEGORY_DDOS, 11, DETECTION_TIME
                )
            ).to.be.revertedWith("ThreatIntel: severity must be between 1-10");
        });

        it("rejects future detection time", async function(){
            await expect(
                contract.connect(orgA).shareThreat(
                    ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                    CATEGORY_DDOS,SEVERITY, futureTime
                )
            ).to.be.revertedWith("ThreatIntel: detection time cannot be in the future");
        });
    });

    //Accessing Threats
    describe("getThreat", function(){
        let threatID;

        beforeEach(async function(){
            await contract.registerOrganisation(orgA.address, "Org A");
            await contract.registerOrganisation(orgB.address, "Org B");

            //share a threat and capture the returned threat id
            const tx = await contract.connect(orgA).shareThreat(
                ATTACK_PATTERN_HASH,TARGET_SECTOR_HASH,
                CATEGORY_DDOS,SEVERITY,DETECTION_TIME
            );
            const receipt = await tx.wait();
            const event = receipt.logs.find(
                log => log.fragment && log.fragment.name == "ThreatShared"
            );
            threatID = event.args[0];
        });

        it("registered organisation can retrieve a threat", async function(){
            const [sourceOrgHash, attackPatternHash, targetSectorHash, 
                    attackCategory, severityScore, detectionTime, sharedAt] =
                await contract.connect(orgB).getThreat(threatID);

            expect(attackPatternHash).to.equal(ATTACK_PATTERN_HASH);
            expect(attackCategory).to.equal(CATEGORY_DDOS);
            expect(severityScore).to.equal(SEVERITY);
        });

        it("unregistered address cannot retrieve a threat", async function(){
            await expect(
                contract.connect(unregisteredUser).getThreat(threatID)
            ).to.be.revertedWith("ThreatIntel: caller is not a registered organisation");
        });

        it("reverts for non-existen threatID", async function(){
            await expect(
                contract.connect(orgA).getThreat(ethers.encodeBytes32String("fake"))
            ).to.be.revertedWith("ThreatIntel: threat record not found");
        });
    });

    describe("getAllThreatIDs", function(){
        beforeEach(async function(){
            await contract.registerOrganisation(orgA.address, "Org A");
        });

        it("returns empty array when no threats shared", async function(){
            const ids = await contract.connect(orgA).getAllThreatIDs();
            expect(ids.length).to.equal(0);
        });

        it("returns correct IDs after sharing threats", async function(){
            await contract.connect(orgA).shareThreat(
                ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                CATEGORY_DDOS, SEVERITY, DETECTION_TIME
            );
            await contract.connect(orgA).shareThreat(
                ATTACK_PATTERN_HASH_2, TARGET_SECTOR_HASH_2,
                CATEGORY_PORT_SCAN, 5, DETECTION_TIME
            );

            const ids = await contract.connect(orgA).getAllThreatIDs();
            expect(ids.length).to.equal(2);
        });

        it("unregistered address cannot get threat IDs", async function(){
            await expect(
                contract.connect(unregisteredUser).getAllThreatIDs()
            ).to.be.revertedWith("ThreatIntel: caller is not a registered organisation");
        });
    });

    describe("isKnownPattern", function(){
        beforeEach(async function(){
            await contract.registerOrganisation(orgA.address, "Org A");
            await contract.connect(orgA).shareThreat(
                ATTACK_PATTERN_HASH, TARGET_SECTOR_HASH,
                CATEGORY_DDOS, SEVERITY, DETECTION_TIME
            );
        });

        it("returns true for a known attack pattern", async function(){
            const[found,] = await contract.connect(orgA).isKnownPattern(
                ATTACK_PATTERN_HASH
            );
            expect(found).to.equal(true);
        });

        it("returns false for a unknown attack pattern", async function(){
            const[found,] = await contract.connect(orgA).isKnownPattern(
                ATTACK_PATTERN_HASH_2
            );
            expect(found).to.equal(false);
        });
    });
    async function getBlockTimestamp(){
            const block = await ethers.provider.getBlock("latest");
            return block.timestamp
        }
});

