const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("guiaDesktop", {
  isDesktop: true,
  platform: process.platform,
});
