// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;
//Training Data Registry Contract
//Stores a SHA256 hashes of verified training samples
//Duplicate samples are rejected

contract TrainingDataRegistry{
    address public owner;
    mapping(address => bool) public authorisedRegistrars;

    modifier onlyOwner() {
        require(
            msg.sender == owner,
            "TrainingDataRegistry: caller is not owner"
        );
        _;
    }

    modifier onlyAuthorised() {
        require(
            authorisedRegistrars[msg.sender],
            "TrainingDataRegistry: caller is not authorised"
        );
        _;
    }

    //Data Structures
    mapping(bytes32 => bool) public registeredSamples;

    mapping(bytes32 => uint256) public sampleTimestamps;

    mapping(bytes32 => address) public sampleRegistrars;

    uint256 public sampleCount;

    //Events
    event SampleRegistered(
        bytes32 indexed sampleHash,
        address indexed registrar,
        uint256 timestamp
    );

    event RegistrarAuthorised(address indexed registrar);

    event RegistrarRevoked(address indexed registrar);

    //Constructor
    constructor() {
        owner = msg.sender;
        authorisedRegistrars[msg.sender] = true;
        emit RegistrarAuthorised(msg.sender);
    }

    //Acess Control Features
    //Granting an address permissions to log and register training samples
    function authoriseRegistrar(address registrar) external onlyOwner {
        require(registrar != address(0), "TrainingDataRegistry: zero address");
        require(!authorisedRegistrars[registrar],"TrainingDataRegistry: already authorised");
        authorisedRegistrars[registrar] = true;
        emit RegistrarAuthorised(registrar);
    }
    function revokeRegistrar(address registrar) external onlyOwner{
        authorisedRegistrars[registrar] = false;
        emit RegistrarRevoked(registrar);
    }

    //Register Sample
    function registerSample(bytes32 sampleHash) external onlyAuthorised{
        require(
            sampleHash != bytes32(0),
            "TrainingDataRegistry: invalid sample hash"
        );
        //Check for duplicate sampled
        require(
            !registeredSamples[sampleHash],
            "TrainingDataRegistry: Sample hash already registered"
        );

        //Mark as Registered
        registeredSamples[sampleHash] = true;
        sampleTimestamps[sampleHash] = block.timestamp;
        sampleRegistrars[sampleHash] = msg.sender;
        sampleCount++;

        emit SampleRegistered(sampleHash, msg.sender, block.timestamp);
    }

    //view functions
    function isRegistered(bytes32 sampleHash) external view returns (bool){
        return registeredSamples[sampleHash];
    }

    //Return training sample details
    function getSampleDetails(bytes32 sampleHash) external view returns (bool registered, uint256 timestamp, address registrar){
        return(
            registeredSamples[sampleHash],
            sampleTimestamps[sampleHash],
            sampleRegistrars[sampleHash]
        );
    }

    //Return sample count
    function getSampleCount() external view returns (uint256){
        return sampleCount;
    }

    //Check if an address is authorised registrar
    function isAuthorised(address registrar) external view returns (bool){
        return authorisedRegistrars[registrar];
    }
}