const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("MultiPartyValidation", function(){
    let contract;
    let owner;
    let validator1;
    let validator2;
    let validator3;
    let nonValidator;

    const DECISION_ID_1 = ethers.encodeBytes32String("decision_001");
    const DECISION_ID_2 = ethers.encodeBytes32String("decision_002");
    const DECISION_ID_3 = ethers.encodeBytes32String("decision_003");

    const STATUS_PENDING = 0;
    const STATUS_APPROVED = 1;
    const STATUS_REJECTED = 2;

    beforeEach(async function(){
        [owner, validator1, validator2, validator3, nonValidator] =
        await ethers.getSigners();

        const ContractFactory = await ethers.getContractFactory("MultiPartyValidation");
        contract = await ContractFactory.deploy([
            validator1.address,
            validator2.address,
            validator3.address
        ]);

        await contract.waitForDeployment();
    });

    //Deployment
    describe("Deployment", function(){
        it("should register the deployer as owner", async function(){
            expect(await contract.owner()).to.equal(owner.address);
        });
        it("should register all three validators correctly", async function(){
            const validators = await contract.getValidators();
            expect(validators[0]).to.equal(validator1.address);
            expect(validators[1]).to.equal(validator2.address);
            expect(validators[2]).to.equal(validator3.address);
        });

        it("should not mark non validators as validators", async function(){
            expect(await contract.isValidator(nonValidator.address)).to.equal(false);
        });

        it("should initialise submissionCount to zero", async function(){
            expect(await contract.submissionCount()).to.equal(0);
        });

        it("should initialise finalisedCount to zero", async function(){
            expect(await contract.finalisedCount()).to.equal(0);
        });

        it("should set REQUIRED_VOTES to 2", async function(){
            expect(await contract.REQUIRED_VOTES()).to.equal(2);
        });

        it("should reject deployment with zero address validator", async function(){
            const ContractFactory = await ethers.getContractFactory("MultiPartyValidation");

            await expect(
                ContractFactory.deploy([
                    validator1.address,
                    ethers.ZeroAddress,
                    validator3.address
                ])
            ).to.be.revertedWith("MultiPartyValidation: zero address in validators");
        });

        it("should reject deployment with duplicate validators", async function(){
            const ContractFactory = await ethers.getContractFactory("MultiPartyValidation");

            await expect(
                ContractFactory.deploy([
                    validator1.address,
                    validator1.address,
                    validator3.address
                ])
            ).to.be.revertedWith("MultiPartyValidation: duplicate validator address");
        });
    });

    describe("submitForValidation", function(){
        it("anyone can submit a detection for validation", async function(){
            await expect(
                contract.connect(nonValidator).submitForValidation(DECISION_ID_1)
            ).to.emit(contract, "ValidationSubmitted")
        });

        it("submission count increments after each submission", async function(){
            await contract.submitForValidation(DECISION_ID_1);
            expect(await contract.submissionCount()).to.equal(1);

            await contract.submitForValidation(DECISION_ID_2);
            expect(await contract.submissionCount()).to.equal(2);
        });

        it("submitted detection starts as Pending", async function(){
            await contract.submitForValidation(DECISION_ID_1);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_PENDING);
        });

        it("rejects zero decision ID", async function(){
            await expect(
                contract.submitForValidation("0x0000000000000000000000000000000000000000000000000000000000000000")
            ).to.be.revertedWith("MultiPartyValidation: invalid decision ID");
        });

        it("rejects duplicate submission", async function(){
            await contract.submitForValidation(DECISION_ID_1);
            await expect(
                contract.submitForValidation(DECISION_ID_1)
            ).to.be.revertedWith("MultiPartyValidation: already submitted");
        });

        it("isPending returns true after submission", async function(){
            await contract.submitForValidation(DECISION_ID_1);
            expect(await contract.isPending(DECISION_ID_1)).to.equal(true);
        });
    });

    describe("castVote", function(){
        beforeEach(async function(){
            await contract.submitForValidation(DECISION_ID_1);
        });

        it("validator can cast an approve vote", async function(){
            await expect(
                contract.connect(validator1).castVote(DECISION_ID_1, true)
            ).to.emit(contract, "VoteCast")
        });

        it("validator can cast a reject vote", async function(){
            await expect(
                contract.connect(validator1).castVote(DECISION_ID_1, false)
            ).to.emit(contract, "VoteCast")
        });

        it("Non-validator cannot cast a vote", async function(){
            await expect(
                contract.connect(nonValidator).castVote(DECISION_ID_1, true)
            ).to.be.revertedWith("MultiPartyValidation: caller is not a validator");
        });

        it("validator cannot vote twice on the same detection", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await expect(
                contract.connect(validator1).castVote(DECISION_ID_1, true)
            ).to.be.revertedWith("MultiPartyValidation: validator has already voted");
        });

        it("cannot vote on a detection that was not submitted", async function(){
            await expect(
                contract.connect(validator1).castVote(DECISION_ID_2, true)
            ).to.be.revertedWith("MultiPartyValidation: detection not submitted");
        });

        it("records each validator vote correctly", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);

            const[voted1, vote1] = await contract.getValidatorVote(
                DECISION_ID_1, validator1.address
            );
            const[voted2, vote2] = await contract.getValidatorVote(
                DECISION_ID_1, validator2.address
            );

            expect(voted1).to.equal(true);
            expect(vote1).to.equal(true);
            expect(voted2).to.equal(true);
            expect(vote2).to.equal(false);
        });
    });

    describe("Approval - 2 out of 3", function(){
        beforeEach(async function(){
            await contract.submitForValidation(DECISION_ID_1);
        });

        it("Remains pending after only one approval", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_PENDING);
        });

        it("becomes approved after 2 approvals", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, true);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_APPROVED);
        });

        it("Emits ValidationFinshed after approval", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await expect(
                contract.connect(validator2).castVote(DECISION_ID_1, true)
            ).to.emit(contract, "ValidationFinalised");
        });

        it("isApproved returns true after 2 approvals", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, true);
            expect(await contract.isApproved(DECISION_ID_1)).to.equal(true);
    });

    it("cannot vote after detection is already approved", async function(){
        await contract.connect(validator1).castVote(DECISION_ID_1, true);
        await contract.connect(validator2).castVote(DECISION_ID_1, true);
        await expect(
            contract.connect(validator3).castVote(DECISION_ID_1, true)
        ).to.be.revertedWith("MultiPartyValidation: validation already finalised");
    });

    it("finalised count increments after approval", async function(){
        await contract.connect(validator1).castVote(DECISION_ID_1, true);
        await contract.connect(validator2).castVote(DECISION_ID_1, true);
        expect(await contract.finalisedCount()).to.equal(1);
    });
});

    describe("Rejection - 2 out of 3", function(){
        beforeEach(async function(){
            await contract.submitForValidation(DECISION_ID_1);
        });
        it("remains pending after 1 rejection", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, false);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_PENDING);
        });

        it("becomes rejected after 2 rejections", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, false);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_REJECTED);
        });

        it("isRejected returns true after 2 rejections", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, false);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);
            expect(await contract.isRejected(DECISION_ID_1)).to.equal(true);
        });

        it("mixed votes - 1 approve 1 reject stays pending", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_PENDING);
        });

        it("mixed votes - 2 approve 1 reject resolves as approved", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);
            await contract.connect(validator3).castVote(DECISION_ID_1, true);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_APPROVED);
        });

        it("mixed votes - 1 approve 2 reject resolves as rejected", async function(){
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, false);
            await contract.connect(validator3).castVote(DECISION_ID_1, false);
            expect(await contract.getStatus(DECISION_ID_1)).to.equal(STATUS_REJECTED);
        });
    });

    describe("getValidationRecord", function(){
        it("returns correct record after submision and votes", async function(){
            await contract.submitForValidation(DECISION_ID_1);
            await contract.connect(validator1).castVote(DECISION_ID_1, true);
            await contract.connect(validator2).castVote(DECISION_ID_1, true);

            const [status, approvalCount, rejectionCount, submittedAt, finalisedAt, submittedBy] =
                await contract.getValidationRecord(DECISION_ID_1);

            expect(status).to.equal(STATUS_APPROVED);
            expect(approvalCount).to.equal(2);
            expect(rejectionCount).to.equal(0);
            expect(submittedBy).to.equal(owner.address);
        });

        it("reverts for detection that was never submitted", async function(){
            await expect(
                contract.getValidationRecord(DECISION_ID_1)
            ).to.be.revertedWith("MultiPartyValidation: detection not found");
        });
    });

    async function getBlockTimestamp(){
        const block = await ethers.provider.getBlock("latest");
        return block.timestamp;
    }
});
