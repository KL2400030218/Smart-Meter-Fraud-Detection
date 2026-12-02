/**
 * compile.js
 * ----------
 * Compiles FraudDetectionRegistry.sol using the npm `solc` package
 * (installed from the npm registry, not binaries.soliditylang.org) and
 * writes the output in Hardhat's standard artifact JSON format, so the
 * rest of the Hardhat toolchain (ethers.getContractFactory, tests,
 * deployment scripts) works exactly as it would after `npx hardhat
 * compile` in an environment with unrestricted network access.
 */
const fs = require("fs");
const path = require("path");
const solc = require("solc");

const CONTRACTS_DIR = path.join(__dirname, "..", "contracts");
const ARTIFACTS_DIR = path.join(__dirname, "..", "artifacts", "contracts");

function compile() {
  const contractFile = "FraudDetectionRegistry.sol";
  const source = fs.readFileSync(path.join(CONTRACTS_DIR, contractFile), "utf8");

  const input = {
    language: "Solidity",
    sources: {
      [contractFile]: { content: source },
    },
    settings: {
      optimizer: { enabled: true, runs: 200 },
      outputSelection: {
        "*": {
          "*": ["abi", "evm.bytecode.object", "evm.deployedBytecode.object"],
        },
      },
    },
  };

  const output = JSON.parse(solc.compile(JSON.stringify(input)));

  if (output.errors) {
    const fatal = output.errors.filter((e) => e.severity === "error");
    for (const err of output.errors) {
      console.log(err.formattedMessage || err.message);
    }
    if (fatal.length > 0) {
      throw new Error("Solidity compilation failed with errors.");
    }
  }

  const contractName = "FraudDetectionRegistry";
  const compiled = output.contracts[contractFile][contractName];

  const artifact = {
    _format: "hh-sol-artifact-1",
    contractName,
    sourceName: `contracts/${contractFile}`,
    abi: compiled.abi,
    bytecode: "0x" + compiled.evm.bytecode.object,
    deployedBytecode: "0x" + compiled.evm.deployedBytecode.object,
    linkReferences: {},
    deployedLinkReferences: {},
  };

  const outDir = path.join(ARTIFACTS_DIR, contractFile);
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(
    path.join(outDir, `${contractName}.json`),
    JSON.stringify(artifact, null, 2)
  );

  // Hardhat also expects a debug/build-info-ish companion file for some
  // plugins; a minimal .dbg.json satisfies hardhat-ethers's artifact reader.
  fs.writeFileSync(
    path.join(outDir, `${contractName}.dbg.json`),
    JSON.stringify({ _format: "hh-sol-dbg-1", buildInfo: null }, null, 2)
  );

  console.log(`Compiled ${contractName} successfully.`);
  console.log(`ABI functions: ${compiled.abi.filter((x) => x.type === "function").map((x) => x.name).join(", ")}`);
  console.log(`Bytecode size: ${(compiled.evm.bytecode.object.length / 2)} bytes`);
}

compile();
