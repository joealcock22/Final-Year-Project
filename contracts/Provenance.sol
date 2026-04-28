//SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;
//records each CNN model version and link detection decisions back to the model which produced it
//providing full decision explainability

contract DecisionProvenance{
    //access control
    address public owner;
    mapping(address => bool) public authorisedAgents;

    modifier onlyOwner() {
        require(
            msg.sender == owner,
            "DecisionProvenance: caller is not owner"
        );
        _;
    }
    modifier onlyAuthorised() {
        require(
            authorisedAgents[msg.sender],
            "DecisionProvenance: caller is not an authorised agent"
        );
        _;
    }

    struct ModelVersion {
        bytes32 modelHash;
        bytes32 datasetHash;
        uint256 accuracy;
        uint256 f1Score;
        address registeredBy;
        uint256 timestamp;
        bool active;
    }

    struct DecisionLink {
        bytes32 decisionID;
        bytes32 modelHash;
        uint256 timestamp;
    }

    mapping(bytes32 => ModelVersion) public modelVersions;

    mapping(bytes32 => DecisionLink) public decisionLinks;

    bytes32[] public modelHistory;

    uint256 public modelCount;

    uint256 public decisionCount;

    //events
    event ModelRegistered(
         bytes32 indexed modelHash,
         bytes32 indexed datasetHash,
         uint256 accuracy,
         uint256 f1Score,
         address indexed registeredBy,
         uint256 timestamp
    );

    event DecisionLinked(
        bytes32 indexed decisionID,
        bytes32 indexed modelHash,
        uint256 timestamp
    );

    event AgentAuthorised (address indexed agent);

    event AgentRevoked(address indexed agent);

    constructor() {
        owner = msg.sender;
        authorisedAgents[msg.sender] = true;
        emit AgentAuthorised(msg.sender);
    }

    //access control functions
    function authoriseAgent(address agent) external onlyOwner {
        require(agent != address(0), "DecisionProvenance: zero address");
        authorisedAgents[agent] = true;
        emit AgentAuthorised(agent);
    }

    function revokeAgent(address agent) external onlyOwner {
        authorisedAgents[agent] = false;
        emit AgentRevoked(agent);
    }

    //Register Model Version
    function registerModel(
        bytes32 modelHash,
        bytes32 datasetHash,
        uint256 accuracy,
        uint256 f1Score
    ) external onlyAuthorised{
        require(modelHash != bytes32(0), "DecisionProvenance: invalid model hash");
        require(datasetHash != bytes32(0), "DecisionProvenance: invalid dataset hash");
        require(accuracy <= 10000, "DecisionProvenance: accuracy exceeds 100%");
        require(f1Score <= 10000, "DecisionProvenance: F1 score exceeds 100%");
        require(
            !modelVersions[modelHash].active,
            "DecisionProvenance: model version already registered"
        );
        modelVersions[modelHash] = ModelVersion({
            modelHash: modelHash,
            datasetHash: datasetHash,
            accuracy: accuracy,
            f1Score: f1Score,
            registeredBy: msg.sender,
            timestamp: block.timestamp,
            active: true
        });
        modelHistory.push(modelHash);
        modelCount++;

        emit ModelRegistered(
            modelHash,
            datasetHash,
            accuracy,
            f1Score,
            msg.sender,
            block.timestamp
        );
    }

    //link decision to model
    function linkDecision(
        bytes32 decisionID,
        bytes32 modelHash
    ) external onlyAuthorised{
        require(decisionID != bytes32(0), "DecisionProvenance: invalid decision ID");
        require(modelHash != bytes32(0), "DecisionProvenance: invalid model hash");
        require(
            modelVersions[modelHash].active,
            "DecisionProvenance: model version not registered"
        );
        require(
            decisionLinks[decisionID].decisionID == bytes32(0),
            "DecisionProvenance: decision already linked"
        );
        decisionLinks[decisionID] = DecisionLink({
            decisionID: decisionID,
            modelHash: modelHash,
            timestamp: block.timestamp
        });
        decisionCount++;

        emit DecisionLinked(decisionID, modelHash, block.timestamp);
    }

    //View functions
    function getModelVersion(bytes32 modelHash) external view returns (
        bytes32 datasetHash,
        uint256 accuracy,
        uint256 f1Score,
        address registeredBy,
        uint256 timestamp,
        bool active

    ){
        ModelVersion memory m = modelVersions[modelHash];
        require(m.active, "DecisionProvenance: model version not found");
        return(
            m.datasetHash,
            m.accuracy,
            m.f1Score,
            m.registeredBy,
            m.timestamp,
            m.active
        );
    }

    function getDecisionProvenance(bytes32 decisionID) external view returns(
        bytes32 modelHash,
        bytes32 datasetHash,
        uint256 accuracy,
        uint256 f1Score,
        uint256 decisionTimestamp,
        uint256 modelTimestamp
    ){
        DecisionLink memory d = decisionLinks[decisionID];
        require(
            d.decisionID != bytes32(0),
            "DecisionProvenance: decision not found"
        );

        ModelVersion memory m = modelVersions[d.modelHash];

        return(
            d.modelHash,
            m.datasetHash,
            m.accuracy,
            m.f1Score,
            d.timestamp,
            m.timestamp
        );
    }

    function isModelRegistered(bytes32 modelHash) external view returns (bool){
        return modelVersions[modelHash].active;
    }

    function isDecisionLinked(bytes32 decisionID) external view returns (bool){
        return decisionLinks[decisionID].decisionID != bytes32(0);
    }

    function getModelHistory() external view returns (bytes32[] memory){
        return modelHistory;
    }

    function getModelAtIndex(uint256 index) external view returns (bytes32){
        require(index<modelHistory.length, "DecisionProvenance: index out of bounds");
        return modelHistory[index];
    }

    function isAuthorised(address agent) external view returns (bool) {
        return authorisedAgents[agent];
    }
}