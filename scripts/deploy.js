//deploys all five smart contracts in the correct dependency order

import pkg from "hardhat";
const { ethers } = pkg;
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function main(){
    const[owner, validator1, validator2, validator3, orgA] =
        await ethers.getSigners();


    console.log("=".repeat(60));
    console.log("BLOCKCHAIN AI FRAMEWORK - CONTRACT DEPLOYMENT");
    console.log("=".repeat(60));
    console.log(`\nDeploying from owner account: ${owner.address}`);
    console.log(`Network    :   ${(await ethers.provider.getNetwork()).name}`);
    console.log(`Chain ID   :   ${(await ethers.provider.getNetwork()).chainID}`);

    const ownerBalance = await ethers.provider.getBalance(owner.address);
    console.log(`Owner balance  :   ${ethers.formatEther(ownerBalance)}ETH\n`);

    const deployedContract = [];

    //Contract 1 - Alert Verification
    console.log("=".repeat(60));
    console.log("[1/5] Deploying AlertVerification...");
    console.log("=".repeat(60));

    const AlertVerification = await ethers.getContractFactory("AlertVerification");
    const alertVerification = await AlertVerification.deploy();
    await alertVerification.waitForDeployment();

    const alertAddress = await alertVerification.getAddress();
    deployedContract.AlertVerification = alertAddress;

    console.log(`Alert Verification deployed to : ${alertAddress}`);
    console.log(`Owner auto-authorised as detector: true`);

    //Contract 2 - Training Data Registry
    console.log("\n" + "=".repeat(60));
    console.log("[2/5] Deploying TrainingDataRegistry...");
    console.log("=".repeat(60));

    const TrainingDataRegistry = await ethers.getContractFactory("TrainingDataRegistry");
    const trainingDataRegistry = await TrainingDataRegistry.deploy();
    await trainingDataRegistry.waitForDeployment();

    const registryAddress = await trainingDataRegistry.getAddress();
    deployedContract.trainingDataRegistry = registryAddress;

    console.log(`TrainingDataRegistry deployed to ${registryAddress}`);
    console.log(`Owner auto-authorised as registrar: true`);

    //Contract 3 - Decision Provenance
    console.log("\n" + "=".repeat(60));
    console.log("[3/5 Deploying Decision Provenace...");
    console.log("=".repeat(60));

    const DecisionProvenance = await ethers.getContractFactory("DecisionProvenance");
    const decisionProvenance = await DecisionProvenance.deploy();
    await decisionProvenance.waitForDeployment();

    const provenanceAddress = await decisionProvenance.getAddress();
    deployedContract.DecisionProvenance = provenanceAddress;

    console.log(`DecisionProvenance deployed to ${provenanceAddress}`);
    console.log(`Owner auto-authorised as agent: true`);

    //Contract 4 - MultiParty Validation
    //requiring 3 validator addresses passed to constructor

    console.log("\n" + "=".repeat(60));
    console.log("[4/5] Deploying MultiPartyValidation...");
    console.log("=".repeat(60));
    console.log(` Validator 1 : ${validator1.address}`);
    console.log(` Validator 2 : ${validator2.address}`);
    console.log(` Validator 3 : ${validator3.address}`);

    const MultiPartyValidation = await ethers.getContractFactory("MultiPartyValidation");
    const multiPartyValidation = await MultiPartyValidation.deploy([
        validator1.address,
        validator2.address,
        validator3.address
    ]);
    await multiPartyValidation.waitForDeployment();

    const multiPartyAddress = await multiPartyValidation.getAddress();
    deployedContract.MultiPartyValidation = multiPartyAddress;

    console.log(`MultiPartyValidation deployed to ${multiPartyAddress}`);
    console.log(` Required votes to finalise: 2 of 3`);


    //Contract 5 - Threat Intelligence Sharing
    console.log("\n" + "=".repeat(60));
    console.log("[5/5] Deploying ThreatIntelligenceSharing...");
    console.log("=".repeat(60));

    const ThreatIntelligenceSharing = await ethers.getContractFactory("ThreatIntelligenceSharing");
    const ThreatIntelSharing = await ThreatIntelligenceSharing.deploy();
    await ThreatIntelSharing.waitForDeployment();


    const ThreatIntelAddress = await ThreatIntelSharing.getAddress();
    deployedContract.ThreatIntelligenceSharing = ThreatIntelAddress;

    console.log(` ThreatIntelligenceSharing deployed to: ${ThreatIntelAddress}`);

    //Post Deployment Setup
    //Authorise owner account as the required role(detector/registrar/agent)
    //across all contracts so the python files can call them
    //using the owner private key during development

    console.log("\n" + "=".repeat(60));
    console.log("POST DEPLOYMENT SETUP");
    console.log("=".repeat(60));

    console.log("\nAlertVerification");
    console.log(` Owner already authorised as detector`);

    console.log("\nTrainingDataRegistry");
    console.log(` Owner already authorised as registrar`);

    console.log("\nDecisionProvenance");
    console.log(` Owner already authorised as agent`);

    console.log("ThreatIntelligenceSharing");
    const registerOrgTx = await ThreatIntelSharing.registerOrganisation(
        owner.address,
        'Development Organisation'
    );

    await registerOrgTx.wait();
    console.log(` Owner registered as organisation`);


    //Verification checks
    console.log("\n" + "=".repeat(60));
    console.log("Verification Checks");
    console.log("=".repeat(60));

    const alertAuthorised = await alertVerification.isAuthorised(owner.address);
    const registryAuthorised = await trainingDataRegistry.isAuthorised(owner.address);
    const provenanceAuth = await decisionProvenance.isAuthorised(owner.address);
    const multiPartyVals = await multiPartyValidation.getValidators();
    const threatRegistered = await ThreatIntelSharing.isRegistered(owner.address);

    console.log(`\nAlertVerification    - owner authorised  : ${alertAuthorised}`);
    console.log(`TrainingDataRegistry   - owner authorised  : ${registryAuthorised}`);
    console.log(`DecisionProvenance     - owner authorised : ${provenanceAuth}`);
    console.log(`MultiPartyValidation   - validators set : ${multiPartyVals.length ===3}`);
    console.log(`ThreatIntelSharing     - owner registered : ${threatRegistered}`);

    //save delpoyment address to json
    const deploymentData = {
        network: "localhost",
        chainID: Number((await ethers.provider.getNetwork()).chainID),
        deployedAt: new Date().toISOString(),
        deployedBy: owner.address,
        validators: {
            validator1: validator1.address,
            validator2: validator2.address,
            validator3: validator3.address
        },
        contracts: deployedContract
    };

    const outputDir = path.join(__dirname, "../deployments");
    const outputFile = path.join(outputDir, "localhost.json");

    if(!fs.existsSync(outputDir)){
        fs.mkdirSync(outputDir, {recursive: true});
    }

    fs.writeFileSync(outputFile, JSON.stringify(deploymentData, null, 2));

    console.log("\n" + "=".repeat(60));
    console.log("DEPLOYMENT COMPLETE");
    console.log("=".repeat(60));
    console.log(`\nAll contract addresses saved to: deployments/localhost.json`);
    console.log("\nContract Addresses:");
    for(const [name, address] of Object.entries(deployedContract)){
        console.log(`   ${name.padEnd(30)}: ${address}`);
    }
    console.log("\nCopy these addresses into python clients or");
    console.log("load them from deployments/localhost.json");
}

main()
    .then(() => process.exit(0))
    .catch((error) => {
        console.error("\nDeployment Failed:");
        console.error(error);
        process.exit(1);
    });