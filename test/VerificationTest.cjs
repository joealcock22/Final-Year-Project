const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("AlertVerification", function(){
    let contract;
    let owner;
    let authorisedDetector;
    let unauthorisedUser;

    // Sample values with same structure as detect.py
    const SAMPLE_DECISIONID = ethers.encodeBytes32String("decision_abc123");
    const SAMPLE_INPUT_HASH = ethers.encodeBytes32String("inputhash_xyz789");
    const SAMPLE_MODEL_HASH = ethers.encodeBytes32String("modelhash_cnn001");
    const IS_ATTACK = true;
    const CONFIDENCE = 67;

    //deploy a fresh contract before each test
    beforeEach(async function(){
        [owner, authorisedDetector, unauthorisedUser] = await ethers.getSigners();

        const ContractFactory = await ethers.getContractFactory("AlertVerification");
        contract = await ContractFactory.deploy();
        await contract.waitForDeployment();
    });

    //Deployment

    describe("Deployment", function()
    {
        it("should set the deployer as owner", async function(){
            expect(await contract.owner()).to.equal(owner.address);
        });

        it("should authorise the owner as a detector by default", async function(){
            expect(await contract.isAuthorised(owner.address)).to.equal(true);
        });

        it("should initialise hasAlert to false", async function(){
            expect(await contract.hasAlert()).to.equal(false);
        });
    });

    //access control
    describe("access control", function(){
        it('owners can authorise new detector', async function(){
            await contract.authoriseDetector(authorisedDetector.address);
            expect(await contract.isAuthorised(authorisedDetector.address)).to.equal(true);
        });

        it("emits DetectorAuthorised Event when authorising", async function(){
            await expect(contract.authoriseDetector(authorisedDetector.address))
                .to.emit(contract, "DetectorAuthorised")
                .withArgs(authorisedDetector.address);
        });

        it("owner can revoke a detector", async function(){
            await contract.authoriseDetector(authorisedDetector.address);
            await contract.revokeDetector(authorisedDetector.address);
            expect(await contract.isAuthorised(authorisedDetector.address)).to.equal(false);
        });

        it("emits Revoke Detector event", async function(){
            await expect(contract.revokeDetector(authorisedDetector.address))
                .to.emit(contract, "DetectorRevoked")
                .withArgs(authorisedDetector.address);
        });

        it("non-owner cannot authorise detectors", async function(){
            await expect(
                contract.connect(unauthorisedUser).authoriseDetector(authorisedDetector.address)
            ).to.be.revertedWith("AlertVerification: caller is not owner");
        });

        it("cannot authorise zero address", async function(){
            await expect(
                contract.authoriseDetector(ethers.ZeroAddress)
            ).to.be.revertedWith("AlertVerification: zero address");
        });
    });

//logging alerts
    describe("logAlert", function(){
        it("authorised detector can log an attack alert", async function(){
            await contract.authoriseDetector(authorisedDetector.address);

            await expect(
                contract.connect(authorisedDetector).logAlert(
                    SAMPLE_DECISIONID,
                    SAMPLE_INPUT_HASH,
                    SAMPLE_MODEL_HASH,
                    IS_ATTACK,
                    CONFIDENCE
                )
            ).to.emit(contract, "AlertLogged");
        });

        it("unauthorised detector cannot log an alert", async function(){
            await expect(
                contract.connect(unauthorisedUser).logAlert(
                    SAMPLE_DECISIONID,
                    SAMPLE_INPUT_HASH,
                    SAMPLE_MODEL_HASH,
                    IS_ATTACK,
                    CONFIDENCE
                )
            ).to.be.revertedWith("AlertVerification: caller is not an authorised detector");
        });

        it("Alert Count increments with every log", async function(){
            await contract.logAlert(
                SAMPLE_DECISIONID,
                SAMPLE_INPUT_HASH,
                SAMPLE_MODEL_HASH,
                IS_ATTACK,
                CONFIDENCE
            );

            expect(await contract.alertCount()).to.equal(1);

            await contract.logAlert(
                ethers.encodeBytes32String("decision_second"),
                SAMPLE_INPUT_HASH,
                SAMPLE_MODEL_HASH,
                false,
                60
            );
            expect(await contract.alertCount()).to.equal(2);
        });

        it("Rejects confidence values above 100", async function(){
            await expect(
                contract.logAlert(
                    SAMPLE_DECISIONID,
                    SAMPLE_INPUT_HASH,
                    SAMPLE_MODEL_HASH,
                    IS_ATTACK,
                    101
                )
            ).to.be.revertedWith("AlertVerification: Confidence must be 0-100");
        });

        it("rejects empty decision ID", async function(){
            await expect(
                contract.logAlert(
                    ethers.ZeroHash,
                    SAMPLE_INPUT_HASH,
                    SAMPLE_MODEL_HASH,
                    IS_ATTACK,
                    CONFIDENCE
                )
            ).to.be.revertedWith("AlertVerification: invalid decisionID");
        });

        it("Rejects empty input hash", async function(){
            await expect(
                contract.logAlert(
                    SAMPLE_DECISIONID,
                    ethers.ZeroHash,
                    SAMPLE_MODEL_HASH,
                    IS_ATTACK,
                    CONFIDENCE
                )
            ).to.be.revertedWith("AlertVerification: invalid inputHash");
        });
    });

    //Retrieving Alerts
    describe("GetLatestAlert", function(){
        it("Reverts if no alert has been logged yet", async function(){
            await expect(contract.getLatestAlert())
            .to.be.revertedWith("AlertVerification: no alerts logged yet");
        });

        it("returns correct data after logging an alert", async function(){
            await contract.logAlert(
                SAMPLE_DECISIONID,
                SAMPLE_INPUT_HASH,
                SAMPLE_MODEL_HASH,
                IS_ATTACK,
                CONFIDENCE
            );

            const[DecisionID, inputHash, modelHash, isAttack, confidence, detector] =
            await contract.getLatestAlert();

            expect(DecisionID).to.equal(SAMPLE_DECISIONID);
            expect(inputHash).to.equal(SAMPLE_INPUT_HASH);
            expect(modelHash).to.equal(SAMPLE_MODEL_HASH);
            expect(isAttack).to.equal(IS_ATTACK);
            expect(confidence).to.equal(CONFIDENCE);
            expect(detector).to.equal(owner.address);
        });

        it("Latest alert is overwritten by a new one", async function(){
            await contract.logAlert(
                SAMPLE_DECISIONID,
                SAMPLE_INPUT_HASH,
                SAMPLE_MODEL_HASH,
                true,
                87
            );

            const NEW_DECISION_ID = ethers.encodeBytes32String("decision_newer");
            await contract.logAlert(
                NEW_DECISION_ID,
                SAMPLE_INPUT_HASH,
                SAMPLE_MODEL_HASH,
                false,
                69
            );

            const[DecisionID, , , isAttack, confidence] = await contract.getLatestAlert();
            expect(DecisionID).to.equal(NEW_DECISION_ID);
            expect(isAttack).to.equal(false);
            expect(confidence).to.equal(69);
        });
    });
});