from pybricks.hubs import TechnicHub
from pybricks.messaging import BLERadio
from pybricks.pupdevices import Motor
from pybricks.parameters import Color, Port, Button, Axis
from pybricks.tools import StopWatch

from ustruct import unpack_from, pack, pack_into
from umath import floor


_HUBID = const(5)
_MOTORPORTS = [Port.B, Port.D, Port.A, Port.C]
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
motors = [None, None, None, None]
imuA = [0.0, 0.0, 0.0]
angles = [0, 0, 0, 0]
speeds = [0, 0, 0, 0]
status = 0
#commandStorage = [pack('<5sB12h',"\x00\x00\x00\x00\x00", _CMD_EMPTY, 0,0,0, 0,0,0, 0,0,0, 0,0,0)]*255
from commandStorageFile import commandStorage
executionQueue = []

hub = TechnicHub()
hub.system.set_stop_button(None)
radio = BLERadio(observe_channels=[0], broadcast_channel=_HUBID)
time = StopWatch()


def getSpeedCmd(speed, counter):
    buffer = bytearray(pack('<B12h',_CMD_SPEED, 0,0,0, 0,0,0, 0,0,0, 0,0,0))
    pack_into('<h', buffer, 1 + 12*(_HUBID - 5) + 2*(counter + floor(counter/2)), speed)
    return buffer


def getMotor(port):
    global motors
    i = _MOTORPORTS.index(port)
    if motors[i]:
        motors[i].close()
    try:
        motors[i] = Motor(port, reset_angle=False)
        motors[i].control.limits(acceleration=20000)
        #print("motor found", port)
    except:
        motors[i] = 0


def getStatus():
    global status
    status = 0
    if(hub.battery.voltage() > 7000):
        status += 1
    for i in range(0, 4):
        if motors[i]:
            status += 2**(i+1)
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
        elif (_HUBID == 5 and subcmd == _SUBCMD_RESET_I) or (_HUBID == 6 and subcmd == _SUBCMD_RESET_II):
            mount1, top1, bottom1, mount2, top2, bottom2 = unpack_from('<hhhhhh', data, 2)
            target = [10*mount1, 10*top1, 10*mount2, 10*top2]
            for i in range(0, 4):
                try:
                    motors[i].reset_angle(target[i])
                except:
                    getMotor(_MOTORPORTS[i])
    else:
        mount1, top1, bottom1, mount2, top2, bottom2 = unpack_from('<hhhhhh', data, 1 + 12*(_HUBID - 5))
        if command == _CMD_SPEED:
            target = [mount1, top1, mount2, top2]
            for i in range(0, 4):
                try:
                    motor = motors[i]
                    if target[i] == 0:
                        motor.brake()
                    else:
                        motor.run(0.001*motor.control.limits()[0]*target[i])
                except:
                    getMotor(_MOTORPORTS[i])
        elif command == _CMD_ANGLE:
            target = [10*mount1, 10*top1, 10*mount2, 10*top2]
            for i in range(0, 4):
                try:
                    motors[i].track_target(target[i])
                except:
                    getMotor(_MOTORPORTS[i])


def getSensorValues():
    global imuA, angles, speeds
    imuA = list(_ORIENT*hub.imu.orientation())
    for i in range(4):
        try:
            angles[i] = motors[i].angle()
            speeds[i] = motors[i].speed(10)
            #print("angle is", angles[i], "speed", speeds[i])
        except:
            getMotor(_MOTORPORTS[i])


def getCommand():
    global buttonMode, loopCounter, executionQueue
    #print("button mode is", buttonMode)
    if buttonMode == _BUTTON_IDLE:
        if hub.button.pressed():
            executeCommand(getSpeedCmd(0, 0))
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
                    mount1, top1, bottom1, mount2, top2, bottom2 = unpack_from('<hhhhhh', command, 1 + 12*(_HUBID - 5))
                    targetAngles = [10*mount1, 10*top1, 10*mount2, 10*top2]
                    for i in range(4):
                        diff = targetAngles[i] - angle
                        tol = motors[i].control.target_tolerances()[1]
                        if diff*diff > tol*tol:
                            return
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
            speed = 0
            if loopCounter < 250:
                speed = 1000
            elif loopCounter < 500:
                speed = -1000
            elif loopCounter < 750:
                executeCommand(_CMD_SHUTDOWN_PACK)

            if speed:
                buttonTimestamp = StopWatch()
                buttonTimestamp.reset()
                counter = 0
                while buttonTimestamp.time() < 500:
                    if buttonMode == _BUTTON_INACTIVE and hub.button.pressed():
                        buttonMode = _BUTTON_SELECT
                        buttonTimestamp.reset()
                        counter += 1
                    if buttonMode == _BUTTON_SELECT and not hub.button.pressed():
                        buttonMode = _BUTTON_INACTIVE
                executeCommand(getSpeedCmd(speed, counter))

            buttonMode = _BUTTON_INACTIVE


def setLedColor():
    global loopCounter
    h = 0
    s = 100
    v = 0
    if(status & 0b01111111 == 0b00111111): # battery, motors, bluetooth
        h = 240
    elif(status & 0b01111111 == 0b00011111): # battery, motors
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
    data = pack('<BB11h', status, currentChecksum, _imuX, _imuY, _imuZ, angles[0]//10, angles[1]//10, angles[2]//10, angles[3]//10, *speeds)
    #print("data is", data)
    radio.broadcast([data])


while(True):
    getCommand()
    getSensorValues()
    getStatus()
    setLedColor()
    transmitSensorValues()
