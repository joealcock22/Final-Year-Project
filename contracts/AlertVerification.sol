// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;
//Contract logs the latest anomaly alert from the CNN model
//Only authorised users can log alerts

contract AlertVerification{
    address public owner;
    //Access Control
    //Adresses authorised to log any alerts
    mapping(address => bool) public authorisedDetectors;

    modifier onlyOwner() {
        require(msg.sender == owner, "AlertVerification: caller is not owner");
        _;

    }

    modifier onlyAuthorised () {
        require(
            authorisedDetectors[msg.sender],
            "AlertVerification: caller is not an authorised detector"
        );
        _;
    }

    //Data Structures
    //Represents a single anomaly detection alert
    struct Alert {
        bytes32 decisionID; //SHA-256 hash from detect.py
        bytes32 inputHash; //SHA-256 hash of the raw network traffic features
        bytes32 modelHash; //SHA-256 hash of the CNN model
        bool isAttack; //true = Attack Detected, false = Benign
        uint8 confidence; //confidence score 1-100
        address detector; //address that submitted the alert
        uint256 timestamp; //block timestamp of submission

    }

    Alert public latestAlert;

    uint256 public alertCount;

    bool public hasAlert;

    //outputted when an alert is logged successfully
    event AlertLogged (
        bytes32 indexed decisionID,
        bytes32 indexed inputHash,
        bytes32 modelHash,
        bool isAttack,
        uint8 confidence,
        address indexed detector,
        uint256 timestamp
    );

    //outputted when an address has granted detector rights
    event DetectorAuthorised(address indexed detector);

    //outputted when an address has detector rights revoked
    event DetectorRevoked(address indexed detector);

    constructor(){
        owner = msg.sender;
        //Owner automatically becomes an authorised detector
        authorisedDetectors[msg.sender] = true;
        emit DetectorAuthorised(msg.sender);
    }

    //Grant an address permissions
    function authoriseDetector(address detector) external onlyOwner{
        require(detector != address(0), "AlertVerification: zero address");
        require(!authorisedDetectors[detector], "Already authorised");
        authorisedDetectors[detector] = true;
        emit DetectorAuthorised(detector);
    }

    //Revoke an address' permissions to log
    function revokeDetector (address detector) external onlyOwner{
        authorisedDetectors[detector] = false;
        emit DetectorRevoked(detector);
    }

    //Core function of the contract, logging an anomaly detection from the CNN
    //comes from detect.py via web3.py after each inference
    function logAlert(
        bytes32 decisionID,
        bytes32 inputHash,
        bytes32 modelHash,
        bool isAttack,
        uint8 confidence
    )external onlyAuthorised{
        require(confidence <= 100, "AlertVerification: Confidence must be 0-100");
        require(decisionID != bytes32(0), "AlertVerification: invalid decisionID");
        require(inputHash != bytes32(0), "AlertVerification: invalid inputHash");

        latestAlert = Alert({
            decisionID : decisionID,
            inputHash : inputHash,
            modelHash : modelHash,
            isAttack : isAttack,
            confidence : confidence,
            detector : msg.sender,
            timestamp : block.timestamp
        });

        alertCount++;
        hasAlert = true;

        emit AlertLogged(
            decisionID,
            inputHash,
            modelHash,
            isAttack,
            confidence,
            msg.sender,
            block.timestamp
        );
    }


    //View Functions
    function getLatestAlert() external view returns (
        bytes32 decisionID,
        bytes32 inputHash,
        bytes32 modelHash,
        bool isAttack,
        uint8 confidence,
        address detector,
        uint256 timestamp
    ){
        require(hasAlert, "AlertVerification: no alerts logged yet");
        Alert memory a = latestAlert;
        return (
            a.decisionID,
            a.inputHash,
            a.modelHash,
            a.isAttack,
            a.confidence,
            a.detector,
            a.timestamp
        );
    }

    function getAlertCount() external view returns(uint256) {
        return alertCount;
    }

    function isAuthorised(address detector) external view returns (bool) {
        return authorisedDetectors[detector];
    }
}

