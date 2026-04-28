//SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

contract ThreatIntelligenceSharing {
    //Access Control
    address public owner;

    mapping(address => bool) public registeredOrganisations;

    mapping(address => string) public organisationNames;

    uint256 public organisationCount;

    modifier onlyOwner(){
        require(
            msg.sender == owner,
            "ThreatIntel: caller is not owner"
        );
        _;
    }


    modifier onlyRegistered(){
        require(
            registeredOrganisations[msg.sender],
            "ThreatIntel: caller is not a registered organisation"
        );
        _;
    }

    //Data Structures
    enum AttackCategory {
        Unknown, //0
        DDoS, //1
        PortScan, //2
        BruteForce, //3
        WebAttack, //4
        Infiltration, //5
        Botnet, //6
        Other
    }

    struct ThreatRecord {
        bytes32 threatID; //Unique ID for this threat record
        bytes32 sourceOrgHash; //Hash of the sharing organsation's identity
        bytes32 attackPatternHash; //Hash of the raw attack pattern
        bytes32 targetSectorHash; //Hash of the targetted sector
        AttackCategory attackCategory; //Type of attack
        uint8 severityScore; //Severity 1-10
        uint256 detectionTime; //When the attack was detected
        uint256 sharedAt; //When this record was shared on-chain
        address sharedBy; //Organisation address that shared this
    }

    mapping(bytes32 => ThreatRecord) private threatRecords;

    bytes32[] public threatIDs;

    uint256 public threatCount;

    //Events
    event ThreatShared(
        bytes32 indexed threatID,
        bytes32 indexed attackPatternHash,
        AttackCategory attackCategory,
        uint8 severityScore,
        address indexed sharedBy,
        uint256 sharedAt
    );

    event OrganisationRegistered(
        address indexed organisation,
        string name,
        uint256 timestamp
    );

    event OrganisationRemoved(
        address indexed organisation,
        uint256     timestamp
    );

    //Constructor
    constructor() {
        owner = msg.sender;
    }

    //Organisation Management
    function registerOrganisation(address organisation, string calldata name) external onlyOwner {
        require(organisation != address(0), "ThreatIntel: zero address");
        require(
            !registeredOrganisations[organisation],
            "ThreatIntel: organisation already registered"
        );
        require(bytes(name).length > 0, "ThreatIntel: name cannot be empty");

        registeredOrganisations[organisation] = true;
        organisationNames[organisation] = name;
        organisationCount++;

        emit OrganisationRegistered(organisation, name, block.timestamp);
    }

    function removeOrganisation(address organisation) external onlyOwner{
        require(
            registeredOrganisations[organisation],
            "ThreatIntel: organisation not registered"
        );

        registeredOrganisations[organisation] = false;
        organisationCount--;

        emit OrganisationRemoved(organisation, block.timestamp);
    }

    //Core function - Share Threat Intelligence
    function shareThreat(
        bytes32 attackPatternHash,
        bytes32 targetSectorHash,
        AttackCategory attackCategory,
        uint8 severityScore,
        uint256 detectionTime
    ) external onlyRegistered returns (bytes32 threatID){
        require(
            attackPatternHash != bytes32(0),
            "ThreatIntel: invalid attack pattern hash"
        );
        require(
            targetSectorHash != bytes32(0),
            "ThreatIntel: invalid target sector hash"
        );

        require(
            severityScore >= 1 && severityScore <= 10,
            "ThreatIntel: severity must be between 1-10"
        );
        require(
            detectionTime <= block.timestamp,
            "ThreatIntel: detection time cannot be in the future"
        );

        threatID = keccak256(abi.encodePacked(
            attackPatternHash,
            targetSectorHash,
            msg.sender,
            block.timestamp
        ));

        require(
            threatRecords[threatID].sharedAt ==0,
            "ThreatIntel: threat record already exists"
        );

        bytes32 sourceOrgHash = keccak256(abi.encodePacked(msg.sender));
        threatRecords[threatID] = ThreatRecord({
            threatID: threatID,
            sourceOrgHash: sourceOrgHash,
            attackPatternHash: attackPatternHash,
            targetSectorHash: targetSectorHash,
            attackCategory: attackCategory,
            severityScore: severityScore,
            detectionTime: detectionTime,
            sharedAt: block.timestamp,
            sharedBy: msg.sender
        });

        threatIDs.push(threatID);
        threatCount++;

        emit ThreatShared(
            threatID,
            attackPatternHash,
            attackCategory,
            severityScore,
            msg.sender,
            block.timestamp
        );

        return threatID;
    }


    //View Functions
    function getThreat(bytes32 threatID) external view onlyRegistered returns(
        bytes32 sourceOrgHash,
        bytes32 attackPatternHash,
        bytes32 targetSectorHash,
        AttackCategory attackCategory,
        uint8 severityScore,
        uint256 detectionTime,
        uint256 sharedAt
    ){
        ThreatRecord memory t = threatRecords[threatID];
        require(t.sharedAt != 0, "ThreatIntel: threat record not found");

        return(
            t.sourceOrgHash,
            t.attackPatternHash,
            t.targetSectorHash,
            t.attackCategory,
            t.severityScore,
            t.detectionTime,
            t.sharedAt
        );
    }

    function getAllThreatIDs() external view onlyRegistered returns (bytes32[] memory) {
    return threatIDs;
    }

    function getAllThreatIDsPaginated(
        uint256 offset,
        uint256 limit
    ) external view onlyRegistered returns(bytes32[] memory page){
        require(offset < threatIDs.length, "ThreatIntel: offset out of bounds");

        uint256 end = offset + limit;
        if (end > threatIDs.length){
            end = threatIDs.length;
        }

        page = new bytes32[](end - offset);
        for (uint256 i = offset; i < end; i++){
            page[i - offset] = threatIDs[i];
        }
        return page;
    }

    function isKnownPattern(
        bytes32 attackPatternHash
    ) external view onlyRegistered returns(bool found, bytes32 matchingThreatID){
        for(uint256 i=0; i<threatIDs.length; i++){
            if(threatRecords[threatIDs[i]].attackPatternHash == attackPatternHash){
                return(true, threatIDs[i]);
            }
        }
        return(false, bytes32(0));
    }

    function getStats() external view returns(
        uint256 totalThreats,
        uint256 totalOrganisations
    ){
        return(threatCount, organisationCount);
    }

    function isRegistered(address organisation) external view returns (bool){
        return registeredOrganisations[organisation];
    }
}
