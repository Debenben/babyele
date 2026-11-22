import { CommanderAbstraction } from "../commanderinterface"
import { SensorAbstraction } from "../sensorinterface"
import { Vec43 } from "../tools"
import { SocketAbstraction } from "./socketinterface"

const HCI_COMMAND_PKT = 0x01;
const HCI_EVENT_PKT = 0x04;

const EVT_LE_META_EVENT = 0x3e;

const LE_SET_SCAN_PARAMETERS_CMD = 0x200b;
const LE_SET_SCAN_ENABLE_CMD = 0x200c;
const LE_SET_ADVERTISING_PARAMETERS_CMD = 0x2006;
const LE_SET_ADVERTISING_DATA_CMD = 0x2008;
const LE_SET_SCAN_RESPONSE_DATA_CMD = 0x2009;
const LE_SET_ADVERTISE_ENABLE_CMD = 0x200a;

const CMD_EMPTY = 0;
const CMD_SPEED = 1;
const CMD_ANGLE = 2;
const CMD_SUBCMD = 3;

const SUBCMD_WAIT = 0;
const SUBCMD_SHUTDOWN = 1;
const SUBCMD_STORE_I = 2;
const SUBCMD_STORE_II = 3;
const SUBCMD_EXECUTE = 4;
const SUBCMD_RESET_I = 5;
const SUBCMD_RESET_II = 6;
const SUBCMD_DIST_CALIB = 7;
const SUBCMD_SYNC = 8;

class Command {
  data: Buffer
  promise: Promise
  callback: (number) => Promise<number>
  checksum: number
  cmd: number
  constructor(data: Buffer) {
    this.data = data;
    this.cmd = data[0] == 0xd9 ? CMD_SUBCMD : data[0] >> 5
    this.checksum = this.cmd;
    for(let i=2; i<26; i++) this.checksum ^= data[i];
    this.promise = new Promise<number>((resolve) => {
      this.callback = (exitStatus: number) => resolve(exitStatus);
    });
  }
}

export class PybricksCommander implements CommanderAbstraction {
  dog: SensorAbstraction;
  socket: SocketAbstraction;
  currentCommand: Command;
  currentChecksums = [0,0,0,0,0,0];
  commandCounter = 0;
  transmissionCheck = 0;

  constructor(dog: SensorAbstraction, socket: SocketAbstraction) {
    this.dog = dog;
    this.socket = socket;
    this.socket.on('data', this.onData.bind(this));
    this.socket.on('error', (e) => console.error(e));
  }

  async onData(data: Buffer) {
    // console.log(data);
    if(data.length < 37) return;
    if(data.readUInt8(15) != 0xff) return; // manufacturer data
    if(data.readUInt16LE(16) != 0x0397) return; // lego
    const id = data.readUInt8(18);
    const type = data.readUInt8(19);
    if(id > 6) return;
    if(id > 0 && id < 5 && type != 0xd4) return;
    if(id > 4 && type != 0xd8) return;
    if(id == 0) { // external control command
      if(this.currentCommand) this.currentCommand.callback(0x24);
      this.currentCommand = new Command(data.subarray(19, 19 + 26));
      return;
    }
    this.currentChecksums[id - 1] = data.readUInt8(21);
    //console.log("currentChecksums", id, this.currentChecksums);
    if(this.currentCommand && this.currentChecksums[id -1] == (this.currentCommand.checksum ^ (this.commandCounter & ((this.currentCommand.cmd == CMD_SUBCMD) << id)))) {
      this.dog.notifyHubStatus(id - 1, data.readUInt8(20), Date.now(), data.readInt8(data.length - 1));
      this.transmissionCheck |= (1 << id);
      if(this.currentCommand.cmd == CMD_SUBCMD) {
        this.commandCounter ^= (1 << id);
	this.currentCommand.data[1] = this.commandCounter;
        const msg = Buffer.alloc(26, 0);
        msg.writeUInt8((6 << 5) | (25 & 0x1F), 0); // type: byte=6, length: 25
        this.currentCommand.data.copy(msg, 1, 1, 26);
        this.setBroadcast(0, msg);
      }
    }
    if(id == 5) this.dog.notifyDogAcceleration([-data.readInt16LE(22), data.readInt16LE(26), -data.readInt16LE(24)]); // [-x, z, -y]
    const motorAngles = [[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN]] as Vec43
    const motorSpeeds = [[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN]] as Vec43
    const topA = [[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN]] as Vec43
    const bottomA = [[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN],[NaN,NaN,NaN]] as Vec43
    if(id < 5) {
      topA[id - 1] = [-data.readInt16LE(22), data.readInt16LE(26), -data.readInt16LE(24)]; // [-x, z, -y]
      motorAngles[id - 1][2] = 10*data.readInt16LE(28);
      motorSpeeds[id - 1][2] = data.readInt16LE(30);
      bottomA[id - 1] = [data.readInt16LE(34), data.readInt16LE(32), data.readInt16LE(36)]; // [y, x, z]
      this.dog.notifyLegAcceleration(topA, bottomA);
    }
    else {
      motorAngles[2*(id - 5)][0] = 10*data.readInt16LE(28);
      motorAngles[2*(id - 5)][1] = 10*data.readInt16LE(30);
      motorAngles[2*(id - 5) + 1][0] = 10*data.readInt16LE(32);
      motorAngles[2*(id - 5) + 1][1] = 10*data.readInt16LE(34);
      motorSpeeds[2*(id - 5)][0] = data.readInt16LE(36);
      motorSpeeds[2*(id - 5)][1] = data.readInt16LE(38);
      motorSpeeds[2*(id - 5) + 1][0] = data.readInt16LE(40);
      motorSpeeds[2*(id - 5) + 1][1] = data.readInt16LE(42);
    }
    this.dog.notifyMotorAngles(motorAngles);
    this.dog.notifyMotorSpeeds(motorSpeeds);
    if(this.currentCommand && (this.transmissionCheck & 0x7e == 0x7e)) {
      if(this.currentCommand.cmd != CMD_ANGLE || this.dog.motorAngles.every((e,i) => e.every((f,j) => Math.abs(f - 10*this.currentCommand.data.readInt16LE(2 + 6*i + 2*j)) < 200.0))) {
        // not requestMotorAngles command or motorAngles reached destination
        this.currentCommand.callback(0x22);
        this.currentCommand = null;
        this.requestKeepalive();
      }
    }
  }

  async connect() {
    this.socket.bindRaw();

    const filter = Buffer.allocUnsafe(16).fill(0);
    const typeMask = (1 << HCI_EVENT_PKT);
    const eventMask2 = (1 << (EVT_LE_META_EVENT - 32));
    filter.writeUInt32LE(typeMask, 0);
    filter.writeUInt32LE(eventMask2, 8);
    this.socket.setFilter(filter);

    this.socket.start();

    this.setScanEnable(false);
    this.setAdvertiseEnable(false);
    this.setScanResponseData();
    this.setAdvertiseParameters();
    this.setScanParameters();
    this.setAdvertiseEnable(true);
    this.setScanEnable(true);

    this.requestKeepalive();
  }

  async disconnect() {
    if(this.currentCommand) this.currentCommand.callback(0x24);
    this.currentCommand = null;
    this.setScanEnable(false);
    this.setAdvertiseEnable(false);
    this.socket.removeAllListeners('data');
    this.socket.stop();
    console.log("disconnecting");
  }

  setScanParameters() {
    const cmd = Buffer.allocUnsafe(11);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_SCAN_PARAMETERS_CMD, 1); // command
    cmd.writeUInt8(0x07, 3); // length

    cmd.writeUInt8(0x00, 4); // type: 0 -> passive, 1 -> active
    cmd.writeUInt16LE(0x00a0, 5); // interval, ms * 0.625
    cmd.writeUInt16LE(0x00a0, 7); // window, ms * 0.625
    cmd.writeUInt8(0x00, 9); // own address type: 0 -> public, 1 -> random
    cmd.writeUInt8(0x00, 10); // filter: 0 -> all event types

    return this.socket.write(cmd);
  }

  setScanEnable(enabled: boolean) {
    const cmd = Buffer.allocUnsafe(6);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_SCAN_ENABLE_CMD, 1); // command
    cmd.writeUInt8(0x02, 3); // length

    cmd.writeUInt8(enabled ? 0x01 : 0x00, 4); // enable: 0 -> disabled, 1 -> enabled
    cmd.writeUInt8(0x00, 5); // filter duplicates: 1 -> filter, 0 -> duplicates

    return this.socket.write(cmd);
  }

  setAdvertiseParameters() {
    const cmd = Buffer.allocUnsafe(19).fill(0);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_ADVERTISING_PARAMETERS_CMD, 1); // command
    cmd.writeUInt8(15, 3); // length

    cmd.writeUInt16LE(0x00a0, 4); // min interval
    cmd.writeUInt16LE(0x00a0, 6); // max interval
    cmd.writeUInt8(0x02, 8); // adv type: 3 -> ADV_NONCONN_IND, 2 -> ADV_SCAN_IND
    cmd.writeUInt8(0x07, 17); // all three channels

    return this.socket.write(cmd);
  }

  setAdvertiseData(data: Buffer) {
    const cmd = Buffer.allocUnsafe(36).fill(0);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_ADVERTISING_DATA_CMD, 1); // command
    cmd.writeUInt8(32, 3); // length

    cmd.writeUInt8(data.length, 4);
    data.copy(cmd, 5);

    return this.socket.write(cmd);
  }

  setScanResponseData() {
    const cmd = Buffer.allocUnsafe(36).fill(0);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_SCAN_RESPONSE_DATA_CMD, 1);
    cmd.writeUInt8(32, 3);

    const data = Buffer.from('080962656E65506330', 'hex'); // length, completeLocalName, benePc0
    cmd.writeUInt8(data.length, 4);
    data.copy(cmd, 5);

    return this.socket.write(cmd);
  }

  setAdvertiseEnable(enabled: boolean) {
    const cmd = Buffer.allocUnsafe(5).fill(0);
    cmd.writeUInt8(HCI_COMMAND_PKT, 0);
    cmd.writeUInt16LE(LE_SET_ADVERTISE_ENABLE_CMD, 1); // command
    cmd.writeUInt8(0x01, 3); // length

    cmd.writeUInt8(enabled ? 0x01 : 0x00, 4); // enable: 0 -> disabled, 1 -> enabled

    return this.socket.write(cmd);
  }

  setBroadcast(channel: number, data: Buffer) {
    const header = Buffer.allocUnsafe(5);
    header.writeUInt8(data.length + 4, 0); // length
    header.writeUInt8(0xff, 1); // manufacturer data
    header.writeUInt16LE(0x0397, 2); // lego
    header.writeUInt8(channel, 4); // pybricks channel nr

    return this.setAdvertiseData(Buffer.concat([header, data]));
  }

  sendCommand(command: number, data: Vec43 | Buffer) {
    if(this.currentCommand) this.currentCommand.callback(0x24);
    this.transmissionCheck = 0;
    const msg = Buffer.alloc(26, 0);
    if(command == CMD_SUBCMD) {
      msg.writeUInt8((6 << 5) | (25 & 0x1F), 0); // type: byte=6, length: 25
      msg.writeUInt8(this.commandCounter, 1);
    }
    else {
      msg.writeUInt8(command << 5, 0); // CMD_SPEED == True, CMD_ANGLE == False
      msg.writeUInt8((6 << 5) | (24 & 0x1F), 1); // type: byte=6, length: 24
      this.commandCounter = 0;
    }
    if(Buffer.isBuffer(data)) {
      data.copy(msg, 2, 0, 24);
    }
    else {
      for(let i = 0; i < 4; i++) {
        for(let j = 0; j < 3; j++) {
          msg.writeInt16LE(data[i][j], 2 + 6*i + 2*j);
        }
      }
    }
    // console.log("sending command", msg);
    this.setBroadcast(0, msg);
    this.currentCommand = new Command(msg);
    return this.currentCommand.promise;
  }

  async requestKeepalive() {
    await new Promise(resolve => setTimeout(resolve, 0));
    if(this.currentCommand) return;
    return this.sendCommand(CMD_SUBCMD, [[SUBCMD_WAIT,0,0], [0,0,0], [0,0,0], [0,0,0]]);
  }

  async requestShutdown() {
    return this.sendCommand(CMD_SUBCMD, [[SUBCMD_SHUTDOWN,0,0], [0,0,0], [0,0,0], [0,0,0]]);
  }

  async requestMotorSpeeds (motorSpeeds: Vec43) {
    // console.log("requesting speed with", motorSpeeds);
    return this.sendCommand(CMD_SPEED, motorSpeeds);
  }

  async requestMotorAngles (motorAngles: Vec43) {
    // console.log("requesting angles with", motorAngles)
    return this.sendCommand(CMD_ANGLE, motorAngles.map(e => e.map(v => v/10)) as Vec43);
  }

  async requestSync (motorAngles: Vec43) {
    // console.log("requesting sync with", motorAngles);
    const data_I  = Buffer.alloc(24, 0);
    const data_II = Buffer.alloc(24, 0);
    data_I.writeUInt8( SUBCMD_RESET_I,  0);
    data_II.writeUInt8(SUBCMD_RESET_II, 0);
    for(let i = 0; i < 2; i++) {
      for(let j = 0; j < 3; j++) {
        data_I.writeInt16LE( 0.1*motorAngles[i][j],     1 + 6*i + 2*j);
        data_II.writeInt16LE(0.1*motorAngles[i + 2][j], 1 + 6*i + 2*j);
      }
    }
    await Promise.race([this.sendCommand(CMD_SUBCMD, data_I), new Promise(resolve => setTimeout(resolve, 500))]);
    return this.sendCommand(CMD_SUBCMD, data_II);
  }
}
