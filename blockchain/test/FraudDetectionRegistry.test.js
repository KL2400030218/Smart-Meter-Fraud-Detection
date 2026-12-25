const { expect } = require("chai");
const { ethers } = require("hardhat");
const crypto = require("crypto");

function sha256Hex(obj) {
  const canonical = JSON.stringify(obj, Object.keys(obj).sort());
  return crypto.createHash("sha256").update(canonical).digest("hex");
}

describe("FraudDetectionRegistry", function () {
  let registry;
  let owner, other;

  beforeEach(async function () {
    [owner, other] = await ethers.getSigners();
    const Registry = await ethers.getContractFactory("FraudDetectionRegistry");
    registry = await Registry.deploy();
    await registry.waitForDeployment();
  });

  it("deploys with record count 0", async function () {
    expect(await registry.getRecordCount()).to.equal(0n);
  });

  it("sets the deployer as owner", async function () {
    expect(await registry.owner()).to.equal(owner.address);
  });

  it("records a fraud record and emits FraudRecorded", async function () {
    const dataHash = sha256Hex({ meterId: "M1015", riskScore: 91 });
    await expect(registry.recordFraud("M1015", 91, "SUSPICIOUS", dataHash))
      .to.emit(registry, "FraudRecorded")
      .withArgs(0n, "M1015", 91n, "SUSPICIOUS", dataHash, anyUint());
    expect(await registry.getRecordCount()).to.equal(1n);
  });

  it("retrieves a stored record correctly", async function () {
    const dataHash = sha256Hex({ meterId: "M1020", riskScore: 75 });
    await registry.recordFraud("M1020", 75, "SUSPICIOUS", dataHash);
    const record = await registry.getFraudRecord(0);
    expect(record[0]).to.equal("M1020");
    expect(record[1]).to.equal(75n);
    expect(record[2]).to.equal("SUSPICIOUS");
    expect(record[3]).to.equal(dataHash);
    expect(record[4]).to.be.greaterThan(0n);
  });

  it("supports multiple records with incrementing ids", async function () {
    const h1 = sha256Hex({ meterId: "M1001", riskScore: 10 });
    const h2 = sha256Hex({ meterId: "M1002", riskScore: 88 });
    await registry.recordFraud("M1001", 10, "NORMAL", h1);
    await registry.recordFraud("M1002", 88, "SUSPICIOUS", h2);
    expect(await registry.getRecordCount()).to.equal(2n);
    const r0 = await registry.getFraudRecord(0);
    const r1 = await registry.getFraudRecord(1);
    expect(r0[0]).to.equal("M1001");
    expect(r1[0]).to.equal("M1002");
  });

  it("rejects an empty meterId", async function () {
    const h = sha256Hex({ x: 1 });
    await expect(registry.recordFraud("", 50, "SUSPICIOUS", h)).to.be.revertedWith("meterId required");
  });

  it("rejects a malformed dataHash (not 64 hex chars)", async function () {
    await expect(registry.recordFraud("M1001", 50, "SUSPICIOUS", "abc123")).to.be.revertedWith(
      "dataHash must be a 64-char SHA-256 hex digest"
    );
  });

  it("rejects riskScore above 100", async function () {
    const h = sha256Hex({ x: 1 });
    await expect(registry.recordFraud("M1001", 150, "SUSPICIOUS", h)).to.be.revertedWith(
      "riskScore must be 0-100"
    );
  });

  it("reverts when reading a non-existent record", async function () {
    await expect(registry.getFraudRecord(0)).to.be.revertedWith("record does not exist");
  });

  it("rejects recordFraud from an unauthorized account", async function () {
    const h = sha256Hex({ x: 1 });
    await expect(registry.connect(other).recordFraud("M9999", 10, "NORMAL", h)).to.be.revertedWith(
      "caller is not authorized"
    );
  });

  it("allows owner to authorize and revoke a writer", async function () {
    const h = sha256Hex({ meterId: "M2001", riskScore: 80 });
    await expect(registry.connect(owner).setWriter(other.address, true))
      .to.emit(registry, "WriterAuthorized")
      .withArgs(other.address, true);

    await expect(registry.connect(other).recordFraud("M2001", 80, "SUSPICIOUS", h)).to.not.be.reverted;

    await registry.connect(owner).setWriter(other.address, false);
    await expect(registry.connect(other).recordFraud("M2001", 80, "SUSPICIOUS", h)).to.be.revertedWith(
      "caller is not authorized"
    );
  });

  it("rejects setWriter from a non-owner account", async function () {
    await expect(registry.connect(other).setWriter(other.address, true)).to.be.revertedWith("only owner");
  });
});

// small helper because chai-matchers' anyValue isn't imported by name here
function anyUint() {
  return require("@nomicfoundation/hardhat-chai-matchers/withArgs").anyUint;
}
