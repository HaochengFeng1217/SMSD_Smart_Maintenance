// Mounted read-only into the Node-RED data directory. Binds the editor to loopback only,
// because the stack runs with host networking (see docker-compose.yml).
module.exports = {
    uiHost: "127.0.0.1",
    uiPort: 1880,
    flowFile: "flows.json",
    flowFilePretty: true,
    userDir: "/data/",
    httpRequestTimeout: 5000,
    logging: {
        console: {
            level: "info",
            metrics: false,
            audit: false
        }
    }
};
