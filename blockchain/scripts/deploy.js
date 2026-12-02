const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const Registry = await ethers.getContractFactory("FraudDetectionRegistry");
  const registry = await Registry.deploy();
  await registry.waitForDeployment();

  const address = await registry.getAddress();
  console.log("FraudDetectionRegistry deployed to:", address);

  // Write deployment info + ABI for the Python/FastAPI backend to consume
  const artifact = require("../artifacts/contracts/FraudDetectionRegistry.sol/FraudDetectionRegistry.json");
  const deploymentInfo = {
    address,
    abi: artifact.abi,
    network: (await ethers.provider.getNetwork()).chainId.toString(),
  };

  const outPath = path.join(__dirname, "..", "deployment.json");
  fs.writeFileSync(outPath, JSON.stringify(deploymentInfo, null, 2));
  console.log("Deployment info written to", outPath);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
