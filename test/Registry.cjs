//Run with npx: hardhat test
const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("TrainingDataRegistry", function(){
    let contract;
    let owner;
    let authorisedRegistrar;
    let unauthorisedUser;

    //sample hashes matching what preprocessing.py would produce
    const SAMPLE_HASH_1 = ethers.encodeBytes32String("samplehash_001");
    const SAMPLE_HASH_2 = ethers.encodeBytes32String("samplehash_002");
    const SAMPLE_HASH_3 = ethers.encodeBytes32String("samplehash_003");

    //deploy a fresh contract before each test
    beforeEach(async function(){
        [owner, authorisedRegistrar, unauthorisedUser] = await ethers.getSigners();

        const ContractFactory = await ethers.getContractFactory("TrainingDataRegistry");
        contract = await ContractFactory.deploy();
        await contract.waitForDeployment();
    });

    describe("Deployment", function(){
        it("Should set the deployer as owner", async function(){
            expect(await contract.owner()).to.equal(owner.address);
        });

        it("Should authorise the owner as a registrar by default", async function(){
            expect(await contract.isAuthorised(owner.address)).to.equal(true);
        });

        it("Should initialise sample count to zero", async function(){
            expect(await contract.sampleCount()).to.equal(0);
        });

        it("Should return false for an unregistered sample", async function(){
            expect(await contract.isRegistered(SAMPLE_HASH_1)).to.equal(false);
        });
    });

    //access control
    describe("Access Control", function(){
        it("Owner can authorise a new registrar", async function(){
            await contract.authoriseRegistrar(authorisedRegistrar.address);
            expect(await contract.isAuthorised(authorisedRegistrar.address))
                .to.equal(true);
        });

        it("Emits RegistrarAuthorised event", async function(){
            await expect(contract.authoriseRegistrar(authorisedRegistrar.address))
                .to.emit(contract, "RegistrarAuthorised")
                .withArgs(authorisedRegistrar.address);
        });

        it("owner can revoke a registrar", async function(){
            await contract.authoriseRegistrar(authorisedRegistrar.address);
            await contract.revokeRegistrar(authorisedRegistrar.address);
            expect(await contract.isAuthorised(authorisedRegistrar.address))
                .to.equal(false);
        });

        it("emits revoke registrar event", async function(){
            await contract.authoriseRegistrar(authorisedRegistrar.address);
            await expect(contract.revokeRegistrar(authorisedRegistrar.address))
                .to.emit(contract, "RegistrarRevoked")
                .withArgs(authorisedRegistrar.address);
        });

        it("non owners cannot authorise registrars", async function(){
            await expect(
                contract.connect(unauthorisedUser).authoriseRegistrar(authorisedRegistrar.address)
            ).to.be.revertedWith("TrainingDataRegistry: caller is not owner");

        });

        it("cannot authorise zero address", async function(){
            await expect(
                contract.authoriseRegistrar(ethers.ZeroAddress)
            ).to.be.revertedWith("TrainingDataRegistry: zero address");
        });
    });

    //Registering Samples
    describe("registerSample", function(){
        it("Authorised registrar can register a hashed sample", async function(){
            await contract.authoriseRegistrar(authorisedRegistrar.address);    
            await expect(
                contract.connect(authorisedRegistrar).registerSample(SAMPLE_HASH_1)
            ).to.emit(contract, "SampleRegistered");
        });

        it("Unauthorised address cannot register a sample", async function(){
            await expect(
                contract.connect(unauthorisedUser).registerSample(SAMPLE_HASH_1)
            ).to.be.revertedWith("TrainingDataRegistry: caller is not authorised");
        });

        it("Sample count increments after each register", async function(){
            await contract.registerSample(SAMPLE_HASH_1);
            expect(await contract.sampleCount()).to.equal(1);

            await contract.registerSample(SAMPLE_HASH_2);
            expect(await contract.sampleCount()).to.equal(2);

            await contract.registerSample(SAMPLE_HASH_3);
            expect(await contract.sampleCount()).to.equal(3);
        });

        it("Rejects zero hash", async function(){
            await expect(
                contract.registerSample(ethers.ZeroHash)
            ).to.be.revertedWith("TrainingDataRegistry: invalid sample hash");
        });

        it("Rejects duplicate sample", async function(){
            await contract.registerSample(SAMPLE_HASH_1);

            await expect(
                contract.registerSample(SAMPLE_HASH_1)
            ).to.be.revertedWith("TrainingDataRegistry: Sample hash already registered");
        });

        it("Emits SampleRegistered event with correct args", async function(){
            await expect(contract.registerSample(SAMPLE_HASH_1))
                .to.emit(contract, "SampleRegistered")
                .withArgs(SAMPLE_HASH_1, owner.address, await getBlockTimestamp());
        });
    });

    //Querying Samples
    describe("isRegistered", function(){
        it("Returns false before a sample is registered", async function(){
            expect(await contract.isRegistered(SAMPLE_HASH_1)).to.equal(false);
        });

        it("Returns true when a sample is registered", async function(){
            await contract.registerSample(SAMPLE_HASH_1);
            expect(await contract.isRegistered(SAMPLE_HASH_1)).to.equal(true);
        });

        it("Returns false for a different hash after registering another", async function(){
            await contract.registerSample(SAMPLE_HASH_1);
            expect(await contract.isRegistered(SAMPLE_HASH_2)).to.equal(false);
        });
    });

    describe("getSampleDetails", function(){
        it("Returns correct details after registration", async function(){
            await contract.registerSample(SAMPLE_HASH_1);

            const[registered, Timestamp, registrar] =
                await contract.getSampleDetails(SAMPLE_HASH_1);

            expect(registered).to.equal(true);
            expect(Timestamp).to.be.gt(0);
            expect(registrar).to.equal(owner.address);
        });

        it("Returns zeroed values for unregistered samples", async function(){
                const[registered, Timestamp, registrar] =
                    await contract.getSampleDetails(SAMPLE_HASH_1);

                expect(registered).to.equal(false);
                expect(Timestamp).to.equal(0);
                expect(registrar).to.equal(ethers.ZeroAddress);
        });

        describe("getSampleCount", function(){
            it("Returns zero when no samples registered", async function(){
                expect(await contract.getSampleCount()).to.equal(0);
            });

            it("returns correct count after registrations", async function(){
                await contract.registerSample(SAMPLE_HASH_1);
                await contract.registerSample(SAMPLE_HASH_2);
                expect(await contract.getSampleCount()).to.equal(2);
            });
        });
    });

    async function getBlockTimestamp(){
        const block = await ethers.provider.getBlock("latest");
        return block.timestamp;
    }
});