// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;
//multiparty validation contract
//requires 2 out od 3 valdators approval or rejection before being considered finalised

contract MultiPartyValidation{
    //access control
    address public owner;
    //three validators fixed at deployment
    address[3] public validators;

    mapping(address => bool) public isValidator;

    modifier onlyOwner(){
        require(
            msg.sender == owner,
            "MultiPartyValidation: caller is not owner"
        );
        _;
    }

    modifier onlyValidator(){
        require(
            isValidator[msg.sender],
            "MultiPartyValidation: caller is not a validator"
        );
        _;
    }

    //Data Structures
    enum ValidationStatus {
        Pending,
        Approved,
        Rejected
    }

    struct ValidationRecord {
        bytes32 decisionID;
        ValidationStatus status;
        uint8 approvalCount;
        uint8 rejectionCount;
        uint256 submittedAt;
        uint256 finalisedAt;
        address submittedBy;
    }

    mapping(bytes32 => ValidationRecord) public validationRecords;

    mapping(bytes32 => mapping(address => bool)) public hasVoted;

    mapping(bytes32 => mapping(address => bool)) public validatorVotes;

    uint256 public submissionCount;

    uint256 public finalisedCount;

    //constants
    uint8 public constant REQUIRED_VOTES = 2;
    uint8 public constant VALIDATOR_COUNT = 3;

    //events
    event ValidationSubmitted(
        bytes32 indexed decisionID,
        address indexed submittedBy,
        uint256 timestamp
    );

    event VoteCast(
        bytes32 indexed decisionID,
        address indexed validator,
        bool approved,
        uint256 timestamp
    );

    event ValidationFinalised(
        bytes32 indexed decisionID,
        ValidationStatus status,
        uint8 approvalCount,
        uint8 rejectionCount,
        uint256 timestamp
    );

    //constructor
    constructor(address[3] memory _Validators) {
        owner = msg.sender;

        for(uint8 i = 0; i < VALIDATOR_COUNT; i++){
            require(
                _Validators[i] != address(0),
                "MultiPartyValidation: zero address in validators"
            );
            //prevent duplicate validator addresses
            for(uint8 j = 0; j < i; j++){
                require(
                    _Validators[i] != _Validators[j],
                    "MultiPartyValidation: duplicate validator address"
                );
            }
            validators[i]    = _Validators[i];
            isValidator[_Validators[i]]    = true;
        }
    }

    //Submit for Validation

    function submitForValidation(bytes32 decisionID) external{
        require(
            decisionID != bytes32(0),
            "MultiPartyValidation: invalid decision ID"
        );
        require(
            validationRecords[decisionID].submittedAt == 0,
            "MultiPartyValidation: already submitted"
        );

        validationRecords[decisionID] = ValidationRecord({
            decisionID: decisionID,
            status: ValidationStatus.Pending,
            approvalCount: 0,
            rejectionCount: 0,
            submittedAt: block.timestamp,
            finalisedAt: 0,
            submittedBy: msg.sender
        });

        submissionCount++;

        emit ValidationSubmitted(decisionID, msg.sender, block.timestamp);
    }

    //Cast Vote
    function castVote(bytes32 decisionID, bool approve) external onlyValidator{
        ValidationRecord storage record = validationRecords[decisionID];

        require(
            record.submittedAt != 0,
            "MultiPartyValidation: detection not submitted"
        );
        require(
            record.status == ValidationStatus.Pending,
            "MultiPartyValidation: validation already finalised"
        );
        require(
            !hasVoted[decisionID][msg.sender],
            "MultiPartyValidation: validator has already voted"
        );

        hasVoted[decisionID][msg.sender]        = true;
        validatorVotes[decisionID][msg.sender] = approve;

        if(approve) {
            record.approvalCount++;
        } else {
            record.rejectionCount++;
        }

        emit VoteCast(decisionID, msg.sender, approve, block.timestamp);

        if(record.approvalCount >= REQUIRED_VOTES) {
            _finalise(decisionID, ValidationStatus.Approved);
        } else if (record.rejectionCount >= REQUIRED_VOTES) {
            _finalise(decisionID, ValidationStatus.Rejected);
        }
    }

    function _finalise(bytes32 decisionID, ValidationStatus status) internal{
        ValidationRecord storage record = validationRecords[decisionID];

        record.status = status;
        record.finalisedAt = block.timestamp;
        finalisedCount++;

        emit ValidationFinalised(
            decisionID,
            status,
            record.approvalCount,
            record.rejectionCount,
            block.timestamp
        );
    }

    function getValidationRecord(bytes32 decisionID) external view returns (
        ValidationStatus status,
        uint8 approvalCount,
        uint8 rejectionCount,
        uint256 submittedAt,
        uint256 finalisedAt,
        address submittedBy
    ){
        ValidationRecord memory r = validationRecords[decisionID];
        require(
            r.submittedAt != 0,
            "MultiPartyValidation: detection not found"
        );
        return(
            r.status,
            r.approvalCount,
            r.rejectionCount,
            r.submittedAt,
            r.finalisedAt,
            r.submittedBy
        );
    }

    function getStatus(bytes32 decisionID) external view returns (uint8){
        return uint8(validationRecords[decisionID].status);
    }

    function isPending(bytes32 decisionID) external view returns (bool) {
        return validationRecords[decisionID].status == ValidationStatus.Pending
            && validationRecords[decisionID].submittedAt != 0;
    }

    function isApproved(bytes32 decisionID) external view returns (bool){
        return validationRecords[decisionID].status == ValidationStatus.Approved;
    }

    function isRejected(bytes32 decisionID) external view returns (bool){
        return validationRecords[decisionID].status == ValidationStatus.Rejected;
    }

    function getValidatorVote (
        bytes32 decisionID,
        address validator
    ) external view returns (bool voted, bool vote){
        return(
            hasVoted[decisionID][validator],
            validatorVotes[decisionID][validator]
        );
    }

    function getValidators() external view returns(address[3] memory) {
        return validators;
    }

    function getCounts() external view returns (
        uint256 submissions,
        uint256 finalised
    ){
        return(submissionCount, finalisedCount);
    }
}
