// Most mezi aplikací a obalem: window.obal { konec(), cela(), electron }
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('obal', { konec: () => ipcRenderer.send('obal:konec'), cela: () => ipcRenderer.send('obal:cela'), electron: process.versions.electron });
