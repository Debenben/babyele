import { BrowserWindow, ipcMain } from "electron";
import * as fs from 'fs';
import { DogAbstraction } from "./dog"
import { Vec43, Move, reservedNames } from "./tools";
import { motorAnglesFromLegAngles, legAnglesFromAcceleration } from "./conversions";

export class MoveController {
  mainWindow: BrowserWindow
  dog: DogAbstraction
  cmdStorage = []

  constructor(mainWindow: BrowserWindow, dog: DogAbstraction) {
    this.mainWindow = mainWindow;
    this.dog = dog;
    this.retrieveData();
    ipcMain.on('editSlot', (event, arg1, arg2) => {
      this.cmdStorage[arg1] = Buffer.from(arg2);
      this.storeData();
    });
    ipcMain.on('executeSlot', (event, arg1, arg2) => {
      this.executeSlot(arg1);
    });
  }

  executeSlot = (id: number) => {
    console.log("execute", id);
  }

  retrieveData = () => {
    fs.readFile('storage.py', (err, fileContent) => {
      if(err) return console.log("error reading file: " + err);
      const eqIndex = fileContent.indexOf('=');
      if (eqIndex === -1) return console.log("could not find equal sign in storage file");
      const arrayBody = fileContent.slice(eqIndex + 1);
      const byteLiteralRegex = /b(['"])((?:\\.|(?!\1).)*)\1/g;
      let match: RegExpExecArray | null;
      this.cmdStorage = [];
      while ((match = byteLiteralRegex.exec(arrayBody)) !== null) {
        const str = match[2];
        const bytes: number[] = [];
        let i = 0;
        while (i < str.length) {
          if (str[i] === '\\' && i + 1 < str.length) {
            const next = str[i + 1];
            if (next === 'x' && i + 3 < str.length) {
              const hex = str.slice(i + 2, i + 4);
              bytes.push(parseInt(hex, 16));
              i += 4;
              continue;
            }
            const escapeMap: Record<string, number> = {
              'n': 0x0a,
              'r': 0x0d,
              't': 0x09,
              '\\': 0x5c,
              "'": 0x27,
              '"': 0x22,
              '0': 0x00,
            };
            if (next in escapeMap) {
              bytes.push(escapeMap[next]);
              i += 2;
              continue;
            }
          }
          bytes.push(str.charCodeAt(i));
          i++;
        }
	const cmd = Buffer.from(bytes);
        this.cmdStorage.push(cmd);
        this.send("notifySlot", this.cmdStorage.length, cmd);
      }
    });
  }

  storeData = () => {
    let data = "commandStorage = [\n";
    const lines = [];
    for(const cmd of this.cmdStorage) {
      let line = "    b'";
      for(const byte of cmd) {
        line += "\\x" + byte.toString(16).padStart(2, "0");
      }
      line += "'";
      lines.push(line);
    }
    data += lines.join(",\n") + "\n]";
    return fs.writeFile('storage.py', data, (err) => {
      if(err) return console.log("error writing file: " + err);
    });
  }

  send = (arg1, arg2, arg3 = null) => {
    if(!this.mainWindow.isDestroyed()) return this.mainWindow.webContents.send(arg1, arg2, arg3);
  }
}
