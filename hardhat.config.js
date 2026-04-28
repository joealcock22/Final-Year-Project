import "@nomicfoundation/hardhat-toolbox";

export default {
    solidity: {
        version: "0.8.19"
    },
    networks: {
        localhost: {
            url: "http://127.0.0.1:8545"
        },
        hardhat: {
            chainId: 31337
        }
    },
    paths: {
        sources:   "./contracts",
        tests:     "./test",
        cache:     "./cache",
        artifacts: "./artifacts"
    }
};