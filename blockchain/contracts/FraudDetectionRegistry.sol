// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title FraudDetectionRegistry
/// @notice Stores tamper-evident fingerprints (SHA-256 hashes) of fraud
/// detection records for smart-meter readings. This contract does NOT
/// store raw consumer data — only a hash + minimal metadata — so it can
/// later be used to verify whether the corresponding off-chain
/// (PostgreSQL) record has been modified.
contract FraudDetectionRegistry {

    struct FraudRecord {
        string meterId;
        uint256 riskScore;
        string status;      // "SUSPICIOUS" or "NORMAL"
        string dataHash;    // SHA-256 hex digest of the canonical record
        uint256 timestamp;  // block timestamp at recording time
    }

    FraudRecord[] private records;

    address public owner;
    mapping(address => bool) public authorizedWriters;

    event WriterAuthorized(address indexed writer, bool authorized);

    event FraudRecorded(
        uint256 indexed recordId,
        string meterId,
        uint256 riskScore,
        string status,
        string dataHash,
        uint256 timestamp
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "only owner");
        _;
    }

    modifier onlyAuthorized() {
        require(authorizedWriters[msg.sender], "caller is not authorized");
        _;
    }

    constructor() {
        owner = msg.sender;
        authorizedWriters[msg.sender] = true;
    }

    /// @notice Grant or revoke write access for recording fraud fingerprints.
    function setWriter(address writer, bool authorized) external onlyOwner {
        require(writer != address(0), "invalid writer address");
        authorizedWriters[writer] = authorized;
        emit WriterAuthorized(writer, authorized);
    }

    /// @notice Register a new fraud record fingerprint on-chain.
    function recordFraud(
        string calldata meterId,
        uint256 riskScore,
        string calldata status,
        string calldata dataHash
    ) external onlyAuthorized returns (uint256 recordId) {
        require(bytes(meterId).length > 0, "meterId required");
        require(bytes(dataHash).length == 64, "dataHash must be a 64-char SHA-256 hex digest");
        require(riskScore <= 100, "riskScore must be 0-100");

        records.push(FraudRecord({
            meterId: meterId,
            riskScore: riskScore,
            status: status,
            dataHash: dataHash,
            timestamp: block.timestamp
        }));

        recordId = records.length - 1;

        emit FraudRecorded(recordId, meterId, riskScore, status, dataHash, block.timestamp);
    }

    /// @notice Retrieve a stored fraud record by its on-chain id.
    function getFraudRecord(uint256 recordId) external view returns (
        string memory meterId,
        uint256 riskScore,
        string memory status,
        string memory dataHash,
        uint256 timestamp
    ) {
        require(recordId < records.length, "record does not exist");
        FraudRecord storage r = records[recordId];
        return (r.meterId, r.riskScore, r.status, r.dataHash, r.timestamp);
    }

    /// @notice Total number of records stored on-chain.
    function getRecordCount() external view returns (uint256) {
        return records.length;
    }
}
