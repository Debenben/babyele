from pybricks.hubs import TechnicHub
from pybricks.messaging import BLERadio
from pybricks.pupdevices import Motor
from pybricks.parameters import Color, Port, Button, Axis
from pybricks.tools import StopWatch
from pybricks.iodevices import PUPDevice
from ustruct import unpack_from, pack, pack_into
from umath import floor, sqrt


_HUBID = const(1)
_MOTORPORT = Port.A
_TILTPORT = Port.B
_DISTANCEPORT = Port.C
_ORIENT = Axis.Z.T

_CMD_EMPTY = const(0)
_CMD_SPEED = const(1)
_CMD_ANGLE = const(2)
_CMD_SUBCMD = const(3)

_SUBCMD_WAIT = const(0)
_SUBCMD_SHUTDOWN = const(1)
_SUBCMD_STORE_I = const(2)
_SUBCMD_STORE_II = const(3)
_SUBCMD_EXECUTE = const(4)
_SUBCMD_RESET_I = const(5)
_SUBCMD_RESET_II = const(6)
_SUBCMD_DIST_CALIB = const(7)
_SUBCMD_SYNC = const(8)

_CMD_SHUTDOWN_PACK = pack('<3B11h',_CMD_SUBCMD, _SUBCMD_SHUTDOWN, _HUBID, 0,0,0,0,0,0,0,0,0,0,0)

_BUTTON_IDLE = const(0)
_BUTTON_ACTIVE = const(1)
_BUTTON_SELECT = const(2)
_BUTTON_INACTIVE = const(3)


loopCounter = 0
buttonMode = _BUTTON_INACTIVE
currentCommand = None
currentChecksum = 0
commandTimestamp = -100000
motor = None
tiltSensor = None
distanceSensor = None
angle = 0
speed = 0
imuA = [0, 0, 0]
tiltA = [0, 0, 0]
distance = 0
status = 0
#commandStorage = [pack('<5sB12h',"\x00\x00\x00\x00\x00", _CMD_EMPTY, 0,0,0, 0,0,0, 0,0,0, 0,0,0)]*255
from commandStorageFile import commandStorage
executionQueue = []

hub = TechnicHub()
hub.system.set_stop_button(None)
radio = BLERadio(observe_channels=[0], broadcast_channel=_HUBID)
time = StopWatch()


class TiltSensor(PUPDevice):
    def __init__(self, port):
        self.io = PUPDevice(port)
    
    __x_post = [0, 0]
    __y_post = [0, 0]
    __z_post = [0, 0]

    def acceleration(self):
        # prediction:
        x_pred = [self.__x_post[0] + self.__x_post[1], self.__x_post[1]]
        y_pred = [self.__y_post[0] + self.__y_post[1], self.__y_post[1]]
        z_pred = [self.__z_post[0] + self.__z_post[1], self.__z_post[1]]
        # measurement:
        [x,y,z] = self.read(3)
        if(x == 45):
            x = sqrt(2*45**2 - y**2 - z**2)
        elif(x == -45):
            x = -sqrt(2*45**2 - y**2 - z**2)
        elif(y == 45):
            y = sqrt(2*45**2 - x**2 - z**2)
        elif(y == -45):
            y = -sqrt(2*45**2 - x**2 - z**2)
        elif(z == 45):
            z = sqrt(2*45**2 - x**2 - y**2)
        elif(z == -45):
            z = -sqrt(2*45**2 - x**2 - y**2)
        # correction:
        applyKv = lambda v, y: [v[0] + 0.133*y, v[1] + 0.00931*y]
        self.__x_post = applyKv(x_pred, x - x_pred[0])
        self.__y_post = applyKv(y_pred, y - y_pred[0])
        self.__z_post = applyKv(z_pred, z - z_pred[0])
        return [self.__x_post[0], self.__y_post[0], self.__z_post[0]]


class FusionDistanceSensor(PUPDevice):
    def __init__(self, port):
        self.io = PUPDevice(port)
        self.param = [25.29, 29.0, 189.7, -0.6374]

    def distance(self):
        _, _d, _, _r = self.read(8)
        _p = self.param
        _dval = _p[0]*_d + _p[1]
        if _r == 0:
            return _dval
        _rval = _p[2]*_r**_p[3]
        if _dval < _rval:
            return _dval
        else:
            return _rval


def getSpeedCmd(speed):
    buffer = bytearray(pack('<B12h',_CMD_SPEED, 0,0,0, 0,0,0, 0,0,0, 0,0,0))
    pack_into('<h', buffer, 5 + 6*(_HUBID - 1), speed)
    return buffer


def getMotor(port):
    global motor
    if motor:
        motor.close()
    try:
        motor = Motor(port, reset_angle=False)
        motor.control.limits(acceleration=20000)
        #print("motor found")
    except:
        motor = 0


def getTiltSensor(port):
    global tiltSensor
    try:
        tiltSensor = TiltSensor(port)
        if(tiltSensor.info()["id"] != 34):
            tiltSensor = 0
        #else:
            #print("tilt found")
    except:
        tiltSensor = 0


def getDistanceSensor(port):
    global distanceSensor
    try:
        distanceSensor = FusionDistanceSensor(port)
        if(distanceSensor.info()["id"] != 37):
            distanceSensor = 0
        #else:
            #print("distance sensor found")
    except:
        distanceSensor = 0


def getStatus():
    global status
    status = 0
    if(hub.battery.voltage() > 7000):
        status += 1
    if(motor):
        status += 2
    if(tiltSensor):
        status += 4
    if(distanceSensor):
        status += 8
    if(time.time() - commandTimestamp < 100):
        status += 32
    if(buttonMode):
        status += 64


def updateCurrentCommand(data):
    global currentCommand, currentChecksum, commandTimestamp, executionQueue
    command = None
    checksum = 0
    if len(data) == 1:
        checksum = data[0][0] & (1 << _HUBID)
        command = b'\x03' + data[0][1:]
    elif len(data) == 2:
        command = (b'\x01' if data[0] else b'\x02') + data[1]
    else:
        #print("received wrong command", data)
        return False
    for i in range(25):
        checksum ^= command[i]
    if currentChecksum != checksum:
        currentChecksum = checksum
        commandTimestamp = time.time()
    if currentCommand == command:
        return False
    executionQueue = []
    currentCommand = command
    return True


def executeCommand(data):
    global commandStorage, executionQueue
    # print("execute", data, executionQueue)
    command = data[0]
    if command == _CMD_EMPTY:
        return
    elif command == _CMD_SUBCMD:
        subcmd = data[1]
        if subcmd == _SUBCMD_WAIT:
            pass
        elif subcmd == _SUBCMD_SHUTDOWN:
            if data[2] == _HUBID or data[2] == 0:
                hub.system.shutdown()
        elif subcmd == _SUBCMD_STORE_I or subcmd == _SUBCMD_STORE_II:
            slot, cmdName, cmd, vals = unpack_from('<B5sB12s', data, 2)
            if subcmd == _SUBCMD_STORE_I:
                commandStorage[slot] = pack_into('<5sB12s', 0, cmdName, cmd, vals)
            else:
                commandStorage[slot] = pack_into('<12s', 13, vals)
        elif subcmd == _SUBCMD_EXECUTE:
            commands = list(unpack_from('<23B', data, 2))
            executionQueue = [executionQueue[0]] + commands + executionQueue[1:] # first command will be popped
        elif (_HUBID < 3 and subcmd == _SUBCMD_RESET_I) or (_HUBID > 2 and subcmd == _SUBCMD_RESET_II):
            [bottom] = unpack_from('<h', data, 6*(((_HUBID + 1) % 2) + 1))
            try:
                motor.reset_angle(bottom*10)
            except:
                getMotor(_MOTORPORT)
        elif subcmd == _SUBCMD_DIST_CALIB:
            hubId = data[2]
            if hubId == 0 or hubId == _HUBID:
                slope, offset, factor, power = unpack_from('<ffff', data, 2)
                try:
                    distanceSensor.param = [slope, offset, factor, power]
                except:
                    getDistanceSensor(_DISTANCEPORT)
    else:
        [bottom] = unpack_from('<h', data, 5 + 6*(_HUBID - 1))
        if command == _CMD_SPEED:
            try:
                if bottom == 0:
                    motor.brake()
                else:
                    motor.run(0.001*motor.control.limits()[0]*bottom)
            except:
                getMotor(_MOTORPORT)
        elif command == _CMD_ANGLE:
            try:
                motor.track_target(bottom*10)
            except:
                getMotor(_MOTORPORT)


def getSensorValues():
    global angle, speed, imuA, tiltA, distance
    imuA = list(_ORIENT*hub.imu.orientation())
    try:
        angle = motor.angle()
        speed = motor.speed(10)
        #print("angle is", angle, "speed", speed)
    except:
        getMotor(_MOTORPORT)
    try:
        tiltA = tiltSensor.acceleration()
        #print("tilt is", tiltA)
    except:
        getTiltSensor(_TILTPORT)
    try:
        if (status & 0b01000000 == 0b01000000): #selected
            if loopCounter == 0:
                distanceSensor.write(5,[9]) #light.on(Color.RED)
            elif loopCounter == 250:
                distanceSensor.write(5,[5]) #light.on(Color.GREEN)
            elif loopCounter == 500:
                distanceSensor.write(5,[3]) #.light.on(Color.BLUE)
            elif loopCounter == 750:
                distanceSensor.write(5,[0]) #light.off()
        else:
            distance = distanceSensor.distance()
            #print("distance is", distance)
    except:
        getDistanceSensor(_DISTANCEPORT)


def getCommand():
    global buttonMode, loopCounter, executionQueue
    #print("button mode is", buttonMode)
    if buttonMode == _BUTTON_IDLE:
        if hub.button.pressed():
            executeCommand(getSpeedCmd(0))
            executionQueue = []
            buttonMode = _BUTTON_ACTIVE
        else:
            receive = None
            try: 
                receive = radio.observe(0)
            except:
                pass
            if receive and updateCurrentCommand(receive):
                executeCommand(currentCommand)
            if len(executionQueue):
                slotId = executionQueue[0]
                command = commandStorage[slotId]
                executeCommand(command)
                if command[0] is not _CMD_ANGLE:
                    executionQueue.pop(0)
                else:
                    [targetAngle] = unpack_from('<h', command, 5 + 6*(_HUBID - 1))
                    diff = 10*targetAngle - angle
                    tol = motor.control.target_tolerances()[1]
                    if diff*diff < tol*tol:
                        executionQueue.pop(0)
    elif buttonMode == _BUTTON_ACTIVE:
        if hub.button.pressed():
            loopCounter = 0
        else:
            buttonMode = _BUTTON_SELECT
    elif buttonMode == _BUTTON_INACTIVE:
        if hub.button.pressed():
            loopCounter = 0
        else:
            buttonMode = _BUTTON_IDLE
    elif buttonMode == _BUTTON_SELECT:
        if hub.button.pressed():
            if loopCounter < 250:
                executeCommand(getSpeedCmd(1000))
            elif loopCounter < 500:
                executeCommand(getSpeedCmd(-1000))
            elif loopCounter < 750:
                executeCommand(_CMD_SHUTDOWN_PACK)
            buttonMode = _BUTTON_INACTIVE


def setLedColor():
    global loopCounter
    h = 0
    s = 100
    v = 0
    if(status & 0b01110111 == 0b00100111): # battery, motor, accelerometer, ignored, empty port, bluetooth commander, not selected
        h = 240
    elif(status & 0b01110111 == 0b00000111): # battery, motor, accelerometer, ignored, empty port, no bluetooth commander, not selected
        h = 160
    elif(status & 0b01000000 == 0b01000000): # selected
        if loopCounter < 250:
            h = 10
            s = 90
            v = 100
        elif loopCounter < 500:
            h = 120
            s = 90
            v = 100
        elif loopCounter < 750:
            h = 250
            s = 90
            v = 100
        else:
            h = 0
            s = 0
            v = 0
    if(loopCounter < 10 or loopCounter > 990):
        h = 0
        s = 0
        v = 100
    elif(loopCounter < 15 or loopCounter > 985):
        h = 0
        s = 0
        v = 20
    elif(status & 0b01000000 == 0b00000000): # not selected
        v = 20 + 2e-4*(500 - loopCounter)**2
    hub.light.on(Color(h, s, v))
    loopCounter = (loopCounter + 1) % 1000


def transmitSensorValues():
    _imuX = int(9806.65*imuA[0])
    _imuY = int(9806.65*imuA[1])
    _imuZ = int(9806.65*imuA[2])
    _tiltX = round(154.0966*tiltA[0]) # avoid ValueError: float too big
    _tiltY = round(154.0966*tiltA[1])
    _tiltZ = round(154.0966*tiltA[2])
    data = pack('<BB9h', status, currentChecksum, _imuX, _imuY, _imuZ, angle//10, speed, _tiltX, _tiltY, _tiltZ, int(distance))
    #print("data is", data)
    radio.broadcast([data])


while(True):
    getCommand()
    getSensorValues()
    getStatus()
    setLedColor()
    transmitSensorValues()
