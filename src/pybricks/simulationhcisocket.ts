import { EventEmitter } from "events";
import { SocketAbstraction } from "./socketinterface";
import { randomBytes } from 'crypto'

export class SimulationHciSocket extends EventEmitter implements SocketAbstraction {
  bleHubs : SimulationPybricksHub[] = []
  bleRandom : RandomBleDevice[] = []
  currentData: Buffer
  sendInterval: setTimeout

  bindRaw() {
    console.log("binding to raw hci simulation socket");
  }

  start() {
    console.log("starting simulation socket");
    for (let i = 1; i<7; i++) {
      setTimeout(() => this.bleHubs.push(new SimulationPybricksHub(this, i)), 2000*Math.random());
      this.bleRandom.push(new RandomBleDevice(this));
    }
    this.sendInterval = setRandomInterval(() => this.bleHubs.forEach(hub => hub.processBroadcast()), 50, 200);
  }

  stop() {
    console.log("stopping simulation socket");
    this.bleHubs = []
    this.bleRandom = []
  }

  setFilter(filter: Buffer) {
    console.log("setting simulation socket filter");
  }

  write(data: Buffer) {
    // console.log("simulation socket received", data);
    this.currentData = data;
  }
}

const setRandomInterval = (intervalFunction: () => void, minDelay: number, maxDelay: number) => {
  let timeout: ReturnType<typeof setTimeout>;
  const runInterval = () => {
    const timeoutFunction = () => {
      intervalFunction();
      runInterval();
    };
    const delay = Math.floor(Math.random() * (maxDelay - minDelay + 1)) + minDelay;
    timeout = setTimeout(timeoutFunction, delay);
  };
  runInterval();
  return {
    clear() { clearTimeout(timeout) },
  };
};

class SimulationMotor {
  rotation: number
  destRotation: number
  maxSpeed: number
  speed: number
  lastRequestTime: number

  constructor(maxSpeed: number) {
    console.log("simulation motor created with maxSpeed", maxSpeed)
    this.maxSpeed = maxSpeed;
    this.rotation = 0;
    this.speed = 0;
    this.destRotation = null
    this.lastRequestTime = Date.now()
  }

  setSpeed(speed: number) {
    this.getRotation()
    let speedFactor = speed/1000;
    if(speedFactor > 1) speedFactor = 1; 
    if(speedFactor < -1) speedFactor = -1; 
    this.speed = this.maxSpeed*speedFactor;
    console.log("simulation motor setting speed to", this.speed)
    this.destRotation = null;
    this.lastRequestTime = Date.now()
  }

  reset(rotation: number) {
    console.log("simulation motor resetting rotation to", rotation)
    this.rotation = rotation;
    this.speed = 0;
    this.destRotation = null;
    this.lastRequestTime = Date.now()
  }

  setDestRotation(rotation: number) {
    this.getRotation()
    console.log("simulation motor setting rotation destination", rotation)
    this.destRotation = rotation;
    this.lastRequestTime = Date.now()
  }

  getRotation() {
    const timeDifference = Date.now() - this.lastRequestTime;
    this.lastRequestTime = Date.now()
    if(this.destRotation != null) {
      const targetDifference = this.destRotation - this.rotation;
      this.rotation += Math.sign(targetDifference)*Math.min(this.maxSpeed*timeDifference, Math.abs(targetDifference));
      this.speed *= 0.8;
      this.speed += Math.abs(targetDifference) > 10 ? 0.2*Math.sign(targetDifference)*this.maxSpeed : 0;
    }
    else {
      this.rotation += timeDifference*this.speed;
    }
    //console.log("simulation motor rotated", timeDifference, "with speed", this.speed)
    return this.rotation;
  }

  getSpeed() {
    return (this.speed + 0.1*(Math.random() - 0.5)*this.maxSpeed)*10000; // 10deg/ms -> deg/s
  }
}

class SimulationTiltSensor {
  acceleration: number[]
  constructor(acceleration: number[]) {
    this.acceleration = acceleration;
  }
  getAcceleration() {
    return this.acceleration.map(e => e + 100*(Math.random() - 0.5));
  }
}

class SimulationPybricksHub {
  socket: SimulationHciSocket
  hubId: number
  broadcastInterval;
  executionInterval;
  motors: SimulationMotor[]
  tiltSensors : SimulationTiltSensor[]
  currentCommand : Buffer
  currentChecksum : number
  commandStorage : Buffer[]
  executionQueue : Buffer[]

  constructor(socket: SimulationHciSocket, hubId: number) {
    console.log("construction simulation hub with id", hubId);
    this.socket = socket;
    this.hubId = hubId;
    this.currentChecksum = 0;
    if(this.hubId < 5) {
      this.motors = [new SimulationMotor(0.0756)];
      this.tiltSensors = [new SimulationTiltSensor([9800, 0, 0]), new SimulationTiltSensor([0, -10000, 0])];
    }
    else {
      this.motors = [new SimulationMotor(0.0882), new SimulationMotor(0.0882), new SimulationMotor(0.0756), new SimulationMotor(0.0756)];
      this.tiltSensors = [new SimulationTiltSensor([0, 0, 9800])];
    }
    this.commandStorage = new Array<Buffer>(255).fill(Buffer.allocUnsafe(30));
    this.executionQueue = [];
    this.broadcastInterval = setRandomInterval(() => {
      var data = Buffer.allocUnsafe(45);
      data.writeUInt8(0xff, 15); // manufacturer data
      data.writeUInt16LE(0x0397, 16) // lego
      data.writeUInt8(this.hubId, 18);
      if(this.hubId < 5) {
        data = data.subarray(0, 41);
        data.writeUInt8(0xd4, 19);
        data.writeUInt8(0b00101111, 20);
      }
      else {
        data.writeUInt8(0xd8, 19);
        data.writeUInt8(0b00111111, 20);
      }
      data.writeUInt8(this.currentChecksum, 21);
      const hubAcceleration = this.tiltSensors[0].getAcceleration();
      data.writeInt16LE(hubAcceleration[0], 22);
      data.writeInt16LE(hubAcceleration[1], 24);
      data.writeInt16LE(hubAcceleration[2], 26);
      data.writeInt16LE(this.motors[0].getRotation(), 28);
      if(this.hubId < 5) {
        data.writeInt16LE(this.motors[0].getSpeed(), 30);
        const bottomAcceleration = this.tiltSensors[1].getAcceleration();
	data.writeInt16LE(bottomAcceleration[0], 32);
	data.writeInt16LE(bottomAcceleration[1], 34);
	data.writeInt16LE(bottomAcceleration[2], 36);
	data.writeInt16LE(0x2222, 38); //colorDistanceSensor
        data.writeInt8(-Math.round(80*Math.random()), 40); //rssi
      }
      else {
        data.writeInt16LE(this.motors[1].getRotation(), 30);
        data.writeInt16LE(this.motors[2].getRotation(), 32);
        data.writeInt16LE(this.motors[3].getRotation(), 34);
        data.writeInt16LE(this.motors[0].getSpeed(), 36);
        data.writeInt16LE(this.motors[1].getSpeed(), 38);
        data.writeInt16LE(this.motors[2].getSpeed(), 40);
        data.writeInt16LE(this.motors[3].getSpeed(), 42);
        data.writeInt8(-Math.round(80*Math.random()), 44); //rssi
      }
      this.socket.emit('data', data);
      //console.log("simulation socket sending", data);
    }, 30 + 30*Math.random(), 200 + 200*Math.random());

    this.executionInterval = setRandomInterval(() => {
      if(this.executionQueue.length) {
        const slotId = this.executionQueue[0];
	const command = this.commandStorage[slotId];
        this.executeCommand(command);
	if(command[0] != 2) this.executionQueue.slice(1); // not CMD_ANGLE
	else { // CMD_ANGLE
	  const tol = 20;
          if(this.hubId < 5) {
            const diff = this.motors[0].getRotation() - command.readInt16LE(6*this.hubId - 1);
	    if(diff*diff > tol*tol) return;
          }
          else {
            let diff = this.motors[0].getRotation() - command.readInt16LE(12*this.hubId - 59);
	    if(diff*diff > tol*tol) return;
            diff = this.motors[1].getRoation() - command.readInt16LE(12*this.hubId - 57);
	    if(diff*diff > tol*tol) return;
            diff = this.motors[2].getRotation() - command.readInt16LE(12*this.hubId - 53);
	    if(diff*diff > tol*tol) return;
            diff = this.motors[3].getRotation() - command.readInt16LE(12*this.hubId - 51);
	    if(diff*diff > tol*tol) return;
          }
        }
        this.executionQueue.slice(1);
      }
    }, 20 + 10*Math.random(), 30 + 10*Math.random());
  }

  processBroadcast() {
    const data = this.socket.currentData;
    if(!data) return;
    if(data.length != 36) return;
    if(data.readUInt32BE(6) != 0xff970300) return; // manufacturer data, lego, lego, channel 0
    let command = data.readUInt8(10) >> 5; // true or false or binary -> speed or angle or subcmd
    if(command == 6) command = 3; // binary array and length -> subcmd
    else if(data.readUInt8(11) != 0xd8) return;
    const cmdData = Buffer.from(data.subarray(11, 36));
    cmdData[0] = command;
    let checksum = 0;
    if(command == 3) checksum ^= (data.readUInt8(11) & (1 << this.hubId));
    for(let i=0; i<25; i++) checksum ^= cmdData.readUInt8(i);
    this.currentChecksum = checksum;
    if(this.currentCommand && cmdData.equals(this.currentCommand)) return;
    this.executionQueue = [];
    this.currentCommand = cmdData;
    this.executeCommand(cmdData);
  }

  executeCommand(data) {
    let command = data.readUInt8(0);
    if(command == 3) { //SUBCMD
      const subcmd = data.readUInt8(1);
      if(subcmd == 1) {
        const hubId  = data.readUInt8(2);
	if(hubId == this.hubId || hubId == 0) {
          console.log("shutting down simulation hub id", this.hubId);
          this.broadcastInterval.clear();
          this.executionInterval.clear();
          this.processBroadcast = (data) => {return;};
	}
      }
      else if(subcmd == 2) {
        console.log("simulation hub", this.hubId, "received STORE_I:", data);
	data.copy(this.commandStorage, 0, 2, 20);
      }
      else if(subcmd == 3) {
        console.log("simulation hub", this.hubId, "received STORE_II:", data);
	data.copy(this.commandStorage, 18, 8, 20);
      }
      else if(subcmd == 4) {
        console.log("simulation hub", this.hubId, "received EXECUTE:", data);
	this.executionQueue = Buffer.concat([data.subarray(2, 25), this.executionQueue]);
      }
      else if((this.hubId == 1 || this.hubId == 2) && subcmd == 5) {
        console.log("reset simulation hub id", this.hubId);
        this.motors[0].reset(data.readInt16LE(6*this.hubId));
      }
      else if((this.hubId == 3 || this.hubId == 4) && subcmd == 6) {
        console.log("reset simulation hub id", this.hubId);
        this.motors[0].reset(data.readInt16LE(6*this.hubId - 12));
      }
      else if((this.hubId == 5 && subcmd == 5) || (this.hubId == 6 && subcmd == 6)){
        console.log("reset simulation hub id", this.hubId);
        this.motors[0].reset(data.readInt16LE(2));
        this.motors[1].reset(data.readInt16LE(4));
        this.motors[2].reset(data.readInt16LE(8));
        this.motors[3].reset(data.readInt16LE(10));
      }
    }
    else if(command == 1) { //SPEED
      if(this.hubId < 5) {
        this.motors[0].setSpeed(data.readInt16LE(6*this.hubId - 1));
      }
      else {
        this.motors[0].setSpeed(data.readInt16LE(12*this.hubId - 59));
        this.motors[1].setSpeed(data.readInt16LE(12*this.hubId - 57));
        this.motors[2].setSpeed(data.readInt16LE(12*this.hubId - 53));
        this.motors[3].setSpeed(data.readInt16LE(12*this.hubId - 51));
      }
    }
    else if(command == 2) { //ANGLE
      if(this.hubId < 5) {
        this.motors[0].setDestRotation(data.readInt16LE(6*this.hubId - 1));
      }
      else {
        this.motors[0].setDestRotation(data.readInt16LE(12*this.hubId - 59));
        this.motors[1].setDestRotation(data.readInt16LE(12*this.hubId - 57));
        this.motors[2].setDestRotation(data.readInt16LE(12*this.hubId - 53));
        this.motors[3].setDestRotation(data.readInt16LE(12*this.hubId - 51));
      }
    }
  }
}

class RandomBleDevice {
  socket: SimulationHciSocket
  broadcastInterval;

  constructor(socket: SimulationHciSocket) {
    console.log("construction random ble device");
    this.socket = socket;
    this.broadcastInterval = setRandomInterval(() => {
      const data = randomBytes(Math.floor(Math.random()*256))
      this.socket.emit('data', data);
    }, 30 + 30*Math.random(), 200 + 200*Math.random());
  }
}
