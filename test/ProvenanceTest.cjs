//Decision Provenance test

const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("DecisionProvenance", function(){
    let contract;
    let owner;
    let authorisedAgent;
    let unauthorisedUser;

    const MODEL_HASH_1 = ethers.encodeBytes32String("modelv1_hash");
    const MODEL_HASH_2 = ethers.encodeBytes32String("modelv2_hash");
    const DATASET_HASH = ethers.encodeBytes32String("dataset_hash");
    const DECISION_ID_1 = ethers.encodeBytes32String("decision_001");
    const DECISION_ID_2 = ethers.encodeBytes32String("decision_002");

    const ACCURACY = 9823;
    const F1_SCORE = 9750;

    beforeEach(async function(){
        [owner, authorisedAgent, unauthorisedUser] = await ethers.getSigners();
 
        const ContractFactory = await ethers.getContractFactory("DecisionProvenance");
        contract = await ContractFactory.deploy();
        await contract.waitForDeployment();
    });
 
    describe("Deployment", function(){
        it("should set the deployer as owner", async function(){
            expect(await contract.owner()).to.equal(owner.address);
        });

        it("should authorise the owner as an agent by default", async function(){
            expect(await contract.isAuthorised(owner.address)).to.equal(true);
        });

        it("should initialise the model count to zero", async function(){
            expect(await contract.modelCount()).to.equal(0);
        });

        it("should initialise decision count to zero", async function(){
            expect(await contract.decisionCount()).to.equal(0);
        });
    });

    //access control tests
    describe("Access Control", function(){
        it("owner can authorise new agent", async function(){
            await contract.authoriseAgent(authorisedAgent.address);
            expect(await contract.isAuthorised(authorisedAgent.address)).to.equal(true);
        });

        it("Emits AgentAuthorised event when authorising", async function(){
            await expect(contract.authoriseAgent(authorisedAgent.address))
                .to.emit(contract, "AgentAuthorised")
        });

        it("Owner can revoke an agent", async function(){
            await contract.authoriseAgent(authorisedAgent.address);
            await expect(contract.revokeAgent(authorisedAgent.address))
                .to.emit(contract, "AgentRevoked")
        });

        it("Non owner cannot authorise", async function(){
            await expect(
                contract.connect(unauthorisedUser).authoriseAgent(authorisedAgent.address)
            ).to.be.revertedWith("DecisionProvenance: caller is not owner");
        });

        it("cannot authorise zero address", async function(){
            await expect(
                contract.authoriseAgent(ethers.ZeroAddress)
            ).to.be.revertedWith("DecisionProvenance: zero address");
        });
    });

    //Register models
    describe("registerModel", function(){
        it("Authorised agent can register a model version", async function(){
            await expect(
                contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE)
            ).to.emit(contract, "ModelRegistered");
        });

        it("unauthorised agent cannot register model", async function(){
            await expect(
                contract.connect(unauthorisedUser).registerModel(
                    MODEL_HASH_1,DATASET_HASH,ACCURACY,F1_SCORE
                )
            ).to.be.revertedWith("DecisionProvenance: caller is not an authorised agent");
        });

        it("model count increments after every registration", async function(){
                await contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE);
                expect(await contract.modelCount()).to.equal(1);

                await contract.registerModel(MODEL_HASH_2, DATASET_HASH, ACCURACY, F1_SCORE);
                expect(await contract.modelCount()).to.equal(2); 
            });

        it("rejects zero model hash", async function(){
            await expect(
                contract.registerModel(ethers.ZeroHash, DATASET_HASH, ACCURACY, F1_SCORE)
            ).to.be.revertedWith("DecisionProvenance: invalid model hash");
        });

        it("rejects zero dataset hash", async function(){
            await expect(
                contract.registerModel(MODEL_HASH_1, ethers.ZeroHash, ACCURACY, F1_SCORE)
            ).to.be.revertedWith("DecisionProvenance: invalid dataset hash");
        });

        it("rejects accuracy above 10000", async function(){
            await expect(
                contract.registerModel(MODEL_HASH_1, DATASET_HASH, 10001, F1_SCORE)
            ).to.be.revertedWith("DecisionProvenance: accuracy exceeds 100%");
        });
        it("rejects F1 score above 10000", async function(){
            await expect(
                contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, 10001)
            ).to.be.revertedWith("DecisionProvenance: F1 score exceeds 100%");
        });

        it("Rejects duplicate model hash", async function(){
            await contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE);
            await expect(
                contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE)
            ).to.be.revertedWith("DecisionProvenance: model version already registered");
        });

        it("model history is updated correctly", async function(){
            await contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE);
            await contract.registerModel(MODEL_HASH_2, DATASET_HASH, ACCURACY, F1_SCORE);

            const history = await contract.getModelHistory();
            expect(history.length).to.equal(2);
            expect(history[0]).to.equal(MODEL_HASH_1);
            expect(history[1]).to.equal(MODEL_HASH_2);
        });
    });


    //Linking Decisions
    describe("linkDecision", function(){
        beforeEach(async function(){
            await contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE);
        });

        it("can link a decision to a registered model", async function(){
            await expect(
                contract.linkDecision(DECISION_ID_1, MODEL_HASH_1)
            ).to.emit(contract, "DecisionLinked")
        });

        it("Unauthorised address cannot link a decision", async function(){
            await expect(
                contract.connect(unauthorisedUser).linkDecision(DECISION_ID_1, MODEL_HASH_1)
            ).to.be.revertedWith("DecisionProvenance: caller is not an authorised agent");
        });

        it("Decision count incrementets after each link", async function() {
            await contract.linkDecision(DECISION_ID_1,MODEL_HASH_1);
            expect(await contract.decisionCount()).to.equal(1);

            await contract.linkDecision(DECISION_ID_2,MODEL_HASH_1);
            expect(await contract.decisionCount()).to.equal(2);
        });

        it("rejects zero decision id", async function(){
            await expect(
                contract.linkDecision(ethers.ZeroHash, MODEL_HASH_1)
            ).to.be.revertedWith("DecisionProvenance: invalid decision ID");
        });

        it("Rejects linking to unregistered model", async function(){
            await expect(
                contract.linkDecision(DECISION_ID_1, MODEL_HASH_2)
            ).to.be.revertedWith("DecisionProvenance: model version not registered");
        });

        it("rejects duplicate decision link", async function(){
            await contract.linkDecision(DECISION_ID_1, MODEL_HASH_1);
            await expect(
                contract.linkDecision(DECISION_ID_1, MODEL_HASH_1)
            ).to.be.revertedWith("DecisionProvenance: decision already linked");
        });

        it("isDecisionLinked returns true after linking", async function(){
            await contract.linkDecision(DECISION_ID_1, MODEL_HASH_1);
            expect(await contract.isDecisionLinked(DECISION_ID_1)).to.equal(true);
        });

        it("isDecisionLinked returns false for an unlinked decision", async function(){
            expect(await contract.isDecisionLinked(DECISION_ID_1)).to.equal(false);
        });
    });

    //Querying provenance
    describe("getDecisionProvenance", function(){
        it("returns full provenance chain for linked decision", async function(){
            await contract.registerModel(MODEL_HASH_1, DATASET_HASH, ACCURACY, F1_SCORE);
            await contract.linkDecision(DECISION_ID_1, MODEL_HASH_1);

            const[
                modelHash,
                datasetHash,
                accuracy,
                f1Score
            ] = await contract.getDecisionProvenance(DECISION_ID_1);

            expect(modelHash).to.equal(MODEL_HASH_1);
            expect(datasetHash).to.equal(DATASET_HASH);
            expect(accuracy).to.equal(ACCURACY);
            expect(f1Score).to.equal(F1_SCORE);
        });

        it("Reverts for unlinked decision", async function(){
            await expect(
                contract.getDecisionProvenance(DECISION_ID_1)
            ).to.be.revertedWith("DecisionProvenance: decision not found");
        });
    });

    describe("getModelVersion", function(){
        it("Returns correct model details after registration", async function(){
            await contract.registerModel(MODEL_HASH_1,DATASET_HASH,ACCURACY,F1_SCORE);

            const[datasetHash, accuracy, f1Score, registeredBy, , active] = await contract.getModelVersion(MODEL_HASH_1);

            expect(datasetHash).to.equal(DATASET_HASH);
            expect(accuracy).to.equal(ACCURACY);
            expect(f1Score).to.equal(F1_SCORE);
            expect(registeredBy).to.equal(owner.address);
            expect(active).to.equal(true);
        });

        it("Reverts for an unregistered model", async function(){
            await expect(
                contract.getModelVersion(MODEL_HASH_1)
            ).to.be.revertedWith("DecisionProvenance: model version not found");
        });
    });

    async function getBlockTimestamp(){
        const block = await ethers.provider.getBlock("latest");
        return block.timestamp;
    }
});