const { task } = require("hardhat/config");
require("@nomicfoundation/hardhat-toolbox");

// Hardhat's default `compile` task downloads the native solc binary from
// binaries.soliditylang.org, which is not reachable from this sandbox's
// restricted network egress. We override it to instead run our own
// compile script (scripts/compile.js), which uses the `solc` package
// installed from the npm registry (an allowed domain) and writes
// artifacts in the exact format Hardhat/ethers expect. Everything
// downstream (ethers.getContractFactory, tests, deployment scripts)
// behaves identically to a normal `npx hardhat compile`.
task("compile", "Compiles the entire project, building all artifacts")
  .setAction(async () => {
    require("./scripts/compile.js");
  });

/** @type import('hardhat/config').HardhatUserConfig */
module.exports = {
  solidity: {
    version: "0.8.24",
    settings: {
      optimizer: { enabled: true, runs: 200 },
    },
  },
  networks: {
    hardhat: {
      chainId: 31337,
    },
    localhost: {
      url: "http://127.0.0.1:8545",
      chainId: 31337,
    },
  },
  paths: {
    sources: "./contracts",
    tests: "./test",
    cache: "./cache",
    artifacts: "./artifacts",
  },
};
