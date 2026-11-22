from pybricks.hubs import InventorHub
from pybricks.messaging import BLERadio
from pybricks.parameters import Color, Button
from pybricks.tools import wait, StopWatch, Matrix

from umath import floor, acos, pi, sqrt, sin, cos, asin, atan2, copysign
from ustruct import unpack_from, pack, pack_into
from urandom import randint

_HUBID = const(0)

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

_SELECT_RETURN = const(7)
_SELECT_TARGET = const(8)
_SELECT_SHUTDOWN = const(9)

_LEG_LENGTH_TOP = const(193.5)
_LEG_LENGTH_BOTTOM = const(244.0)
_LEG_SEPARATION_WIDTH = const(288.0)
_LEG_SEPARATION_LENGTH = const(392.0)
_LEG_MOUNT_HEIGHT = const(36.0)
_LEG_MOUNT_WIDTH = const(76.0)
_LEG_PISTON_HEIGHT = const(96.0)
_LEG_PISTON_WIDTH = const(144.0)
_LEG_PISTON_LENGTH = const(200.0)
_LEG_FOOT_DIAMETER = const(56.0)

_LEG_TOP_HUB_ANGLE = const(0.1243549945)

_MOUNT_MOTOR_RANGE = const(400)
_MOUNT_MOTOR_MAX_SPEED = const(882)
_TOP_MOTOR_RANGE = const(-35000)
_TOP_MOTOR_MAX_SPEED = const(756)
_BOTTOM_MOTOR_RANGE = const(29531)
_BOTTOM_MOTOR_MAX_SPEED = const(756)

_LEDSELECTICONS = [
Matrix(
    [
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,  50, 100,  50,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
    ]
),
Matrix(
    [
        [100,   0,   0,   0,   0],
        [100,  50,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
    ]
),
Matrix(
    [
        [  0,   0,   0,  00, 100],
        [  0,   0,   0,  50, 100],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
    ]
),
Matrix(
    [
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [100,  50,   0,   0,   0],
        [100,   0,   0,   0,   0],
    ]
),
Matrix(
    [
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,  50, 100],
        [  0,   0,   0,   0, 100],
    ]
),
Matrix(
    [
        [  0,  20,  50,  20,   0],
        [  0,  50, 100,  50,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
    ]
),
Matrix(
    [
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,   0,   0,   0,   0],
        [  0,  50, 100,  50,   0],
        [  0,  20,  50,  20,   0],
    ]
),
Matrix(
    [
        [  0,  60,  80,  60,   0],
        [ 60, 100, 100, 100,  60],
        [ 80, 100, 100, 100,  80],
        [ 60, 100, 100, 100,  60],
        [  0,  60,  80,  60,   0],
    ]
),
Matrix(
    [
        [  0,  60,  80,  60,   0],
        [ 60,  30, 100,  30,  60],
        [ 80, 100,   0, 100,  80],
        [ 60,  30, 100,  30,  60],
        [  0,  60,  80,  60,   0],
    ]
),
Matrix(
    [
        [  0,  60,  80,  60,   0],
        [ 60,   0,   0,   0,  60],
        [ 80,   0,   0,   0,  80],
        [ 60,   0, 100,   0,  60],
        [  0,  60, 100,  60,   0],
    ]
)]

_LEDCMDICONS = [
Matrix(
    [
        [100,   0, 100,   0, 100],
        [  0,   0,   0,   0,   0],
        [100,   0,   0,   0, 100],
        [  0,   0,   0,   0,   0],
        [100,   0, 100,   0, 100],
    ]
),
Matrix(
    [
        [  0,   0, 100, 100,   0],
        [  0, 100, 100,   0,   0],
        [100, 100, 100, 100, 100],
        [  0,   0, 100, 100,   0],
        [   0,100, 100,   0,   0],
    ]
),
Matrix(
    [
        [  0,   0, 100,   0,   0],
        [  0,   0, 100,   0,   0],
        [100, 100,   0, 100, 100],
        [  0,   0, 100,   0,   0],
        [  0,   0, 100,   0,   0],
    ]
),
Matrix(
    [
        [100, 100, 100, 100, 100],
        [  0,   0,   0,   0,   0],
        [100, 100, 100, 100, 100],
        [  0,   0,   0,   0,   0],
        [100, 100, 100, 100, 100],
    ]
)]

_NUMBERS = [
    [[1,1,1,1,1],[1,1,1,1,1]],
    [[0,0,0,0,0],[1,1,1,1,1]],
    [[1,0,1,1,1],[1,1,1,0,1]],
    [[1,0,1,0,1],[1,1,1,1,1]],
    [[1,1,1,0,0],[0,1,1,1,1]],
    [[1,1,1,0,1],[1,0,1,1,1]],
    [[1,1,1,1,1],[1,0,1,1,1]],
    [[1,0,0,0,0],[1,1,1,1,1]],
    [[1,1,0,1,1],[1,1,0,1,1]],
    [[1,1,1,0,1],[1,1,1,1,1]],
    [[0,1,1,1,1],[0,0,1,1,0]],
    [[1,1,1,1,1],[0,0,1,1,0]],
    [[0,1,1,1,1],[0,1,0,0,1]],
    [[0,0,1,1,0],[1,1,1,1,1]],
    [[0,1,1,1,1],[0,1,1,0,1]],
    [[0,1,1,1,1],[1,0,1,0,0]]
]

loopCounter = 0
commandCounter = 0
buttonMode = _BUTTON_INACTIVE
transmittedCommand = None
transmittedChecksum = 0
transmissionCheck = 0
selection = _SELECT_RETURN
selectedSpeed = 0
selectedSlot = 0
selectedName = None
showSelection = True
startMovePositions = None
bendForward = [False, True, False, True]
hubSensorData = [None, None, None, None, None, None, None]
hubTimestamps = [-100000, -100000, -100000, -100000, -100000, -100000, -100000]
hubChecksums = [0, 0, 0, 0, 0, 0, 0]
status = 0
#commandStorage = [pack('<5sB12h',"\x00\x00\x00\x00\x00", _CMD_EMPTY, 0,0,0, 0,0,0, 0,0,0, 0,0,0)]*255
from commandStorageFile import commandStorage
executionQueue = []

hub = InventorHub()
hub.system.set_stop_button(None)
hub.speaker.volume(10)
radio = BLERadio(observe_channels=[0,1,2,3,4,5,6], broadcast_channel=_HUBID)
time = StopWatch()


def cosLaw(rSide, lSide, angle):
    return sqrt(abs(rSide*rSide + lSide*lSide - 2*rSide*lSide*cos(angle)))


def invCosLaw(rSide, lSide, oSide):
    cosVal = (rSide*rSide + lSide*lSide - oSide*oSide)/(2*rSide*lSide)
    if cosVal > 1.0:
        cosVal = 1.0
    elif cosVal < -1.0:
        cosVal = -1.0
    return acos(cosVal)


def mat3_T(A):
    return [
        [A[0][0], A[1][0], A[2][0]],
        [A[0][1], A[1][1], A[2][1]],
        [A[0][2], A[1][2], A[2][2]]
    ]


def mat3_mul(A, B):
    C = [[0,0,0],[0,0,0],[0,0,0]]
    for r in range(3):
        for c in range(3):
            C[r][c] = (
                A[r][0]*B[0][c] +
                A[r][1]*B[1][c] +
                A[r][2]*B[2][c]
            )
    return C


def mat3_det(M):
    return (
        M[0][0]*(M[1][1]*M[2][2] - M[1][2]*M[2][1]) -
        M[0][1]*(M[1][0]*M[2][2] - M[1][2]*M[2][0]) +
        M[0][2]*(M[1][0]*M[2][1] - M[1][1]*M[2][0])
    )


def vec3_rotate(v, R):
    x = v[0]
    y = v[1]
    z = v[2]
    return [
        R[0][0]*x + R[0][1]*y + R[0][2]*z,
        R[1][0]*x + R[1][1]*y + R[1][2]*z,
        R[2][0]*x + R[2][1]*y + R[2][2]*z
    ]


def mat3_from_euler(pitch, yaw, roll):
    p = pitch*pi/180.0
    y = yaw*pi/180.0
    r = roll*pi/180.0
    sp, cp = sin(p), cos(p)
    sy, cy = sin(y), cos(y)
    sr, cr = sin(r), cos(r)
    m = [
        [
            cy*cr + sy*sp*sr,
            -cy*sr + sy*sp*cr,
            sy*cp
        ],
        [
            cp*sr,
            cp*cr,
            -sp
        ],
        [
            -sy*cr + cy*sp*sr,
            sy*sr + cy*sp*cr,
            cy*cp
        ]
    ]
    return m


def svd3x3(A):
    M = [[A[i][j] for j in range(3)] for i in range(3)]
    U_T = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    for _ in range(30):
        converged = True
        for p in range(3):
            for q in range(p+1, 3):
                a = sum(M[p][k]**2 for k in range(3))
                b = sum(M[q][k]**2 for k in range(3))
                c = sum(M[p][k]*M[q][k] for k in range(3))
                if abs(c) < 1e-12:
                    if a < b:
                        cs, sn = 0.0, 1.0
                    else:
                        continue
                else:
                    converged = False
                    tau = (b - a) / (2.0*c)
                    t = 1.0 / (abs(tau) + sqrt(1.0 + tau*tau))
                    if tau < 0:
                        t = -t
                    cs = 1.0 / sqrt(1.0 + t*t)
                    sn = t*cs
                for k in range(3):
                    mpk, mqk = M[p][k], M[q][k]
                    M[p][k] = cs*mpk - sn*mqk
                    M[q][k] = sn*mpk + cs*mqk
                for k in range(3):
                    upk, uqk = U_T[p][k], U_T[q][k]
                    U_T[p][k] = cs*upk - sn*uqk
                    U_T[q][k] = sn*upk + cs*uqk
        if converged:
            break
    S = [0.0, 0.0, 0.0]
    for i in range(3):
        S[i] = sqrt(sum(M[i][k]**2 for k in range(3)))
    V_T = [[0.0]*3 for _ in range(3)]
    for i in range(3):
        if S[i] > 1e-12:
            for k in range(3):
                V_T[i][k] = M[i][k] / S[i]
    indices = [0, 1, 2]
    indices.sort(key=lambda x: S[x], reverse=True)
    S_sorted = [S[i] for i in indices]
    U_T_sorted = [U_T[i] for i in indices]
    V_T_sorted = [V_T[i] for i in indices]
    for mat in (U_T_sorted, V_T_sorted):
        for i in range(3):
            norm = sqrt(sum(x**2 for x in mat[i]))
            if norm < 1e-6:
                for unit in [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]:
                    v = unit[:]
                    for j in range(i):
                        dot = sum(mat[j][k]*unit[k] for k in range(3))
                        for k in range(3):
                            v[k] -= dot*mat[j][k]
                    v_norm = sqrt(sum(x**2 for x in v))
                    if v_norm > 1e-4:
                        mat[i] = [x / v_norm for x in v]
                        break
            else:
                mat[i] = [x / norm for x in mat[i]]
    U = [[U_T_sorted[j][i] for j in range(3)] for i in range(3)]
    V = [[V_T_sorted[j][i] for j in range(3)] for i in range(3)]
    return (U, V)


defaultLegPositions = [0.5*_LEG_SEPARATION_LENGTH, -_LEG_MOUNT_HEIGHT,  (0.5*_LEG_SEPARATION_WIDTH - _LEG_MOUNT_WIDTH),
                       0.5*_LEG_SEPARATION_LENGTH, -_LEG_MOUNT_HEIGHT, -(0.5*_LEG_SEPARATION_WIDTH - _LEG_MOUNT_WIDTH),
                      -0.5*_LEG_SEPARATION_LENGTH, -_LEG_MOUNT_HEIGHT,  (0.5*_LEG_SEPARATION_WIDTH - _LEG_MOUNT_WIDTH),
                      -0.5*_LEG_SEPARATION_LENGTH, -_LEG_MOUNT_HEIGHT, -(0.5*_LEG_SEPARATION_WIDTH - _LEG_MOUNT_WIDTH)]


mountAngleOffset = invCosLaw(_LEG_PISTON_HEIGHT, _LEG_PISTON_WIDTH, _LEG_PISTON_LENGTH)


_LIMIT = const(210)
_LATENCY = const(10)
def getEvolvedMotorAngles():
    _unpack = unpack_from
    _hub_data = hubSensorData
    _hub_times = hubTimestamps
    now = time.time()
    _angles = [None]*12
    # bases = [None]*12
    # speeds = [None]*12
    data = _hub_data[1]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[1]
        if _dt > _LIMIT:
            _dt = _LIMIT
        base, speed = _unpack('<hh', data, 8)
        _angles[2] = base*10 + floor(speed*_dt*0.001)
        # bases[2] = base*10
        # speeds[2] = speed
    data = _hub_data[2]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[2]
        if _dt > _LIMIT:
            _dt = _LIMIT
        base, speed = _unpack('<hh', data, 8)
        _angles[5] = base*10 + floor(speed*_dt*0.001)
        # bases[5] = base*10
        # speeds[5] = speed
    data = _hub_data[3]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[3]
        if _dt > _LIMIT:
            _dt = _LIMIT
        base, speed = _unpack('<hh', data, 8)
        _angles[8] = base*10 + floor(speed*_dt*0.001)
        # bases[8] = base*10
        # speeds[8] = speed
    data = _hub_data[4]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[4]
        if _dt > _LIMIT:
            _dt = _LIMIT
        base, speed = _unpack('<hh', data, 8)
        _angles[11] = base*10 + floor(speed*_dt*0.001)
        # bases[11] = base*10
        # speeds[11] = speed
    data = _hub_data[5]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[5]
        if _dt > _LIMIT:
            _dt = _LIMIT
        b0, b1, b3, b4, s0, s1, s3, s4 = _unpack('<hhhhhhhh', data, 8)
        _angles[0] = b0*10 + floor(s0*_dt*0.001)
        _angles[1] = b1*10 + floor(s1*_dt*0.001)
        _angles[3] = b3*10 + floor(s3*_dt*0.001)
        _angles[4] = b4*10 + floor(s4*_dt*0.001)
        # bases[0] = b0*10
        # bases[1] = b1*10
        # bases[3] = b3*10
        # bases[4] = b4*10
        # speeds[0] = s0
        # speeds[1] = s1
        # speeds[3] = s3
        # speeds[4] = s4
    data = _hub_data[6]
    if data is not None:
        _dt = _LATENCY + now - _hub_times[6]
        if _dt > _LIMIT:
            _dt = _LIMIT
        b6, b7, b9, b10, s6, s7, s9, s10 = _unpack('<hhhhhhhh', data, 8)
        _angles[6] = b6*10 + floor(s6*_dt*0.001)
        _angles[7] = b7*10 + floor(s7*_dt*0.001)
        _angles[9] = b9*10 + floor(s9*_dt*0.001)
        _angles[10] = b10*10 + floor(s10*_dt*0.001)
        # bases[6] = b6*10
        # bases[7] = b7*10
        # bases[9] = b9*10
        # bases[10] = b10*10
        # speeds[6] = s6
        # speeds[7] = s7
        # speeds[9] = s9
        # speeds[10] = s10
    # print(now, *_angles, *bases, *speeds)
    return _angles


def getDogAcceleration():
    _data = hubSensorData[5]
    if _data is not None:
        x, y, z = unpack_from('<hhh', _data, 2)
        return [-x, z, -y]


def getTopAccelerations():
    _accelerations = [None, None, None, None]
    _hub_data = hubSensorData
    for i in range(4):
        _data = _hub_data[i + 1]
        if _data is not None:
            x, y, z = unpack_from('<hhh', _data, 2)
            _accelerations[i] = [-x, z, -y]
    return _accelerations


def getBottomAccelerations():
    _accelerations = [None, None, None, None]
    _hub_data = hubSensorData
    for i in range(4):
        _data = _hub_data[i + 1]
        if _data is not None:
            x, y, z = unpack_from('<hhh', _data, 12)
            _accelerations[i] = [y, x, z]
    return _accelerations


def legAnglesFromAccelerations(dogAcceleration, topAcceleration, bottomAcceleration):
    if dogAcceleration is None or None in topAcceleration or None in bottomAcceleration:
        return None
    legAngles = []
    x = dogAcceleration[0]
    y = dogAcceleration[1]
    z = dogAcceleration[2]
    ref = [[-y, z, -x], [-y, -z, x], [-y, z, -x], [-y, -z, x]]
    sign = [-1, 1, -1, 1] # direction of default hub tilt angle
    sHub = sin(_LEG_TOP_HUB_ANGLE)
    cHub = cos(_LEG_TOP_HUB_ANGLE)
    for i in range(4):
        r = ref[i]
        t = vec3_rotate(topAcceleration[i], [[cHub, 0, sign[i]*sHub], [0, 1, 0], [-sign[i]*sHub, 0, cHub]])
        b = bottomAcceleration[i]
        # print("ref", r, "top", t, "bottom", b)
        mountAngle = atan2(t[1], sqrt(t[0]*t[0] + t[2]*t[2])) - atan2(r[1], sqrt(r[0]*r[0] + r[2]*r[2]))
        topAngle = -atan2(t[2], t[0]) + atan2(r[2], r[0])
        bottomAngle = -atan2(b[2], b[0]) + atan2(t[2], t[0])
        legAngles += [mountAngle, topAngle, bottomAngle]
    for i in range(12):
        if legAngles[i] > pi:
            legAngles[i] -= 2*pi
        elif legAngles[i] < -pi:
            legAngles[i] += 2*pi
    return legAngles


def legAnglesFromMotorAngles(motorAngles):
    _topFactor = pi/_TOP_MOTOR_RANGE
    _bottomFactor = pi/_BOTTOM_MOTOR_RANGE
    for i in range(4):
        val = motorAngles[3*i]
        if val is not None:
            pistonLength = _LEG_PISTON_LENGTH + val/_MOUNT_MOTOR_RANGE
            motorAngles[3*i] = invCosLaw(_LEG_PISTON_HEIGHT, _LEG_PISTON_WIDTH, pistonLength) - mountAngleOffset
        val = motorAngles[3*i + 1]
        if val is not None:
            motorAngles[3*i + 1] = val*_topFactor
        val = motorAngles[3*i + 2]
        if val is not None:
            motorAngles[3*i + 2] = val*_bottomFactor
    return motorAngles


def motorAnglesFromLegAngles(legAngles):
    _mountAngleOffset = mountAngleOffset
    for i in range(4):
        val = legAngles[3*i]
        if val is not None:
            pistonLength = cosLaw(_LEG_PISTON_HEIGHT, _LEG_PISTON_WIDTH, val + _mountAngleOffset)
            legAngles[3*i] = (pistonLength - _LEG_PISTON_LENGTH)*_MOUNT_MOTOR_RANGE
        val = legAngles[3*i + 1]
        if val is not None:
            legAngles[3*i + 1] = val*_TOP_MOTOR_RANGE/pi
        val = legAngles[3*i + 2]
        if val is not None:
            legAngles[3*i + 2] = val*_BOTTOM_MOTOR_RANGE/pi
    return legAngles


def legPositionsFromMotorAngles(motorAngles):
    vec = legAnglesFromMotorAngles(motorAngles)
    _legMountWidthSquared = _LEG_MOUNT_WIDTH*_LEG_MOUNT_WIDTH
    for i in range(4):
        mAngle = vec[3*i]
        tAngle = vec[3*i + 1]
        bAngle = vec[3*i + 2]
        if mAngle is not None and tAngle is not None and bAngle is not None:
            bAngle = bAngle + tAngle
            forward = _LEG_LENGTH_TOP*sin(tAngle) + _LEG_LENGTH_BOTTOM*sin(bAngle)
            mHeight = _LEG_LENGTH_TOP*cos(tAngle) + _LEG_LENGTH_BOTTOM*cos(bAngle) - _LEG_MOUNT_HEIGHT
            mAngle = mAngle + atan2(_LEG_MOUNT_WIDTH, mHeight)
            mLength = sqrt(mHeight*mHeight + _legMountWidthSquared)
            vec[3*i] = forward
            vec[3*i + 1] = -mLength*cos(mAngle) #height
            vec[3*i + 2] = mLength*sin(mAngle) #sideways
    for i in (0, 5, 6, 11):
        val = vec[i]
        if val is not None:
            vec[i] = -1*val
    _defPos = defaultLegPositions
    for i in range(12):
        val = vec[i]
        if val is not None:
            vec[i] = val + _defPos[i]
    return vec


def motorAnglesFromLegPositions(positions, bendForward):
    _piHalf = 0.5*pi
    _legMountWidthSquared = _LEG_MOUNT_WIDTH*_LEG_MOUNT_WIDTH
    _legLengthRatio = _LEG_LENGTH_TOP/_LEG_LENGTH_BOTTOM
    _defPos = defaultLegPositions
    for i in range(12):
        if positions[i] is None:
            return [None]*12
        positions[i] -= _defPos[i]
    positions[0] *= -1
    positions[5] *= -1
    positions[6] *= -1
    positions[11] *= -1
    for i in range(4):
        _xpos = positions[3*i]
        _ypos = positions[3*i + 1]
        _zpos = positions[3*i + 2]
        mAngle = atan2(_zpos, -_ypos)
        mLength = -_ypos/cos(mAngle);
        mHeight = sqrt(abs(mLength*mLength - _legMountWidthSquared))
        mountAngle = mAngle - atan2(_LEG_MOUNT_WIDTH, mHeight)
        tbHeight = mHeight + _LEG_MOUNT_HEIGHT
        tbLength = sqrt(tbHeight*tbHeight + _xpos*_xpos)
        phi = atan2(_xpos, tbHeight)
        alpha = invCosLaw(tbLength, _LEG_LENGTH_TOP, _LEG_LENGTH_BOTTOM)
        topAngle = phi + alpha
        bottomAngle = acos(_legLengthRatio*cos(_piHalf - alpha)) - alpha - _piHalf;
        if bendForward[i]:
            topAngle = phi - alpha
            bottomAngle *= -1
        positions[3*i] = mountAngle
        positions[3*i + 1] = topAngle
        positions[3*i + 2] = bottomAngle
    return motorAnglesFromLegAngles(positions)


def dogRotationFromLegPositions(legPositions):
    for v in legPositions:
        if v is None:
            return [[1,0,0],[0,1,0],[0,0,1]]
    A = legPositions
    B = defaultLegPositions
    centroidA = [0,0,0]
    centroidB = [0,0,0]
    for i in range(4):
        centroidA[0] += A[3*i+0]
        centroidA[1] += A[3*i+1]
        centroidA[2] += A[3*i+2]
        centroidB[0] += B[3*i+0]
        centroidB[1] += B[3*i+1]
        centroidB[2] += B[3*i+2]
    centroidA = [centroidA[0]/4, centroidA[1]/4, centroidA[2]/4]
    centroidB = [centroidB[0]/4, centroidB[1]/4, centroidB[2]/4]
    AA = [0]*12
    BB = [0]*12
    for i in range(4):
        AA[3*i+0] = A[3*i+0] - centroidA[0]
        AA[3*i+1] = A[3*i+1] - centroidA[1]
        AA[3*i+2] = A[3*i+2] - centroidA[2]
        BB[3*i+0] = B[3*i+0] - centroidB[0]
        BB[3*i+1] = B[3*i+1] - centroidB[1]
        BB[3*i+2] = B[3*i+2] - centroidB[2]
    H = [[0,0,0],[0,0,0],[0,0,0]]
    for i in range(4):
        ax = AA[3*i+0]; ay = AA[3*i+1]; az = AA[3*i+2]
        bx = BB[3*i+0]; by = BB[3*i+1]; bz = BB[3*i+2]
        H[0][0] += ax*bx; H[0][1] += ax*by; H[0][2] += ax*bz
        H[1][0] += ay*bx; H[1][1] += ay*by; H[1][2] += ay*bz
        H[2][0] += az*bx; H[2][1] += az*by; H[2][2] += az*bz
    U, V = svd3x3(H)
    R = mat3_mul(V, mat3_T(U))
    if mat3_det(R) < 0:
        V[0][2] = -V[0][2]
        V[1][2] = -V[1][2]
        V[2][2] = -V[2][2]
        R = mat3_mul(V, mat3_T(U))
    return R


def dogRotationFromMotorAngles(motorAngles):
    legPositions = legPositionsFromMotorAngles(motorAngles)
    return dogRotationFromLegPositions(legPositions)


def dogPositionFromMotorAngles(motorAngles):
    legPositions = legPositionsFromMotorAngles(motorAngles)
    averagePosition = [0, 0, 0]
    for i in range(12):
        if legPositions[i] is not None:
            averagePosition[i % 3] += 0.25*legPositions[i]
        else:
            return [None, None, None]
    #return averagePosition
    return vec3_rotate(averagePosition, dogRotationFromLegPositions(legPositions));


def getBoundSpeed(speed):
    if speed > 1000:
        return 1000
    elif speed < -1000:
        return -1000
    return round(speed)


def flipBendDirection(legIds):
    global bendForward
    for id in legIds:
        if bendForward[id]:
            hub.speaker.beep(2000, 50)
            hub.speaker.beep(800, 50)
            bendForward[id] = False
        else:
            hub.speaker.beep(800, 50)
            hub.speaker.beep(2000, 50)
            bendForward[id] = True


def moveLegPositions(moveSpeed):
    global startMovePositions
    norm = 0
    for i in range(12):
        val = moveSpeed[i]
        norm += val*val
    if norm > 0:
        norm = 1.0/sqrt(norm)
        for i in range(12):
            moveSpeed[i] *= norm
    motorAnglesEvolved = getEvolvedMotorAngles()
    legPositions = legPositionsFromMotorAngles(motorAnglesEvolved.copy())
    if startMovePositions is None:
        startMovePositions = legPositions.copy()
    targetPositions = startMovePositions.copy()
    currentDiff = 0
    for i in range(12): 
        if moveSpeed[i] != 0 and legPositions[i] is not None and startMovePositions[i] is not None:
            diff = legPositions[i] - startMovePositions[i]
            currentDiff += diff*diff
    currentDiff = sqrt(currentDiff) + 100
    for i in range(12):
        if moveSpeed[i] != 0 and targetPositions[i] is not None:
            targetPositions[i] += currentDiff*moveSpeed[i]
    targetMotorAngles = motorAnglesFromLegPositions(targetPositions, bendForward)
    motorSpeeds = [0,0,0, 0,0,0, 0,0,0, 0,0,0]
    for i in range(12):
        if targetMotorAngles[i] is not None and motorAnglesEvolved[i] is not None:
            motorSpeeds[i] = targetMotorAngles[i] - motorAnglesEvolved[i]
    maxSpeed = abs(max(motorSpeeds, key=abs))
    if maxSpeed < 0.1:
        return executeCommand(getSpeedCmd(0, 0))
    elif maxSpeed < 1000.0:
        # print("smaller")
        maxSpeed = 1
    else:
        maxSpeed = 1000/maxSpeed
    for i in range(12):
        motorSpeeds[i] = floor(motorSpeeds[i]*maxSpeed)
    return executeCommand(pack('<B12h',_CMD_SPEED, *motorSpeeds))


def getSpeedCmd(speed, counter):
    buffer = bytearray(pack('<B12h',_CMD_SPEED, 0,0,0, 0,0,0, 0,0,0, 0,0,0))
    pack_into('<h', buffer, 1 + 2*counter, speed)
    return buffer


def getStatus():
    global status
    status = 0
    if(hub.battery.voltage() > 7000):
        status += 1
    status += 32
    ts = time.time()
    for i in range(1, 7):
        if(ts - hubTimestamps[i] > 2000):
            status -= 32
            break
    if(buttonMode):
        status += 64


def updateCurrentCommand(data):
    global hubSensorData, hubChecksums, hubTimestamps, executionQueue
    command = None
    checksum = 0
    if len(data) == 1:
        checksum = data[0][0] & (1 << _HUBID)
        command = b'\x03' + data[0][1:]
    elif len(data) == 2:
        command = (b'\x01' if data[0] else b'\x02') + data[1]
    else:
        # print("received wrong command", receive)
        return False  
    for i in range(25):
        checksum ^= command[i]
    hubChecksums[0] = checksum
    if hubSensorData[0] == command:
        return False
    executionQueue = []
    hubTimestamps[0] = time.time()
    hubSensorData[0] = command
    return True


def executeCommand(data):
    global commandStorage, executionQueue
    # print("execute", data, executionQueue)
    command = data[0]
    if command == _CMD_EMPTY:
        popQueueIfEqual(data)
    elif command == _CMD_SUBCMD:
        subcmd = data[1]
        if subcmd == _SUBCMD_WAIT:
            sendCommand(data)
        elif subcmd == _SUBCMD_SHUTDOWN:
            sendCommand(data)
            if data[2] == _HUBID:
                hub.speaker.beep(1000, 20)
                wait(100)
                hub.speaker.beep(1000, 20)
                wait(100)
                hub.speaker.beep(1000, 20)
                wait(100)
                hub.speaker.beep(1000, 20)
                wait(100)
                hub.system.shutdown()
        elif subcmd == _SUBCMD_STORE_I or subcmd == _SUBCMD_STORE_II:
            slot, cmdName, cmd, vals = unpack_from('<B5sB12s', data, 2)
            if subcmd == _SUBCMD_STORE_I:
                commandStorage[slot] = pack_into('<5sB12s', 0, cmdName, cmd, vals)
            else:
                commandStorage[slot] = pack_into('<12s', 13, vals)
            popQueueIfEqual(data)
        elif subcmd == _SUBCMD_EXECUTE:
            popQueueIfEqual(data)
            commands = list(unpack_from('<23B', data, 2))
            executionQueue = commands + executionQueue
        elif subcmd == _SUBCMD_SYNC:
            legAngles = legAnglesFromAccelerations(getDogAcceleration(), getTopAccelerations(), getBottomAccelerations())
            if legAngles is None:
                hub.speaker.beep(20, 400)
                return
            motorAngles = motorAnglesFromLegAngles(legAngles)
            for i in range(12):
                motorAngles[i] = int(motorAngles[i]//10)
            executeCommand(pack('<2B6hB5h',_CMD_SUBCMD, _SUBCMD_RESET_I, *motorAngles[0:6], 0,0,0,0,0,0))
            hub.speaker.beep(500, 100)
            wait(300)
            executeCommand(pack('<2B6hB5h',_CMD_SUBCMD, _SUBCMD_RESET_II, *motorAngles[6:12], 0,0,0,0,0,0))
            hub.speaker.beep(500, 100)
        else:
            sendCommand(data)
    else:
        sendCommand(data)


def getSensorData():
    global hubSensorData, hubTimestamps, hubChecksums, commandCounter, transmissionCheck
    _isSubCmd = transmittedCommand[0] == _CMD_SUBCMD
    for i in range(1, 7):
        receive = None
        try:
            receive = radio.observe(i)
        except:
            pass
        if receive:
            if receive[0] == hubSensorData[i]:
                continue
            else:
                hubSensorData[i] = receive[0]
                hubTimestamps[i] = time.time()
                hubChecksums[i] = receive[0][1]
                if _isSubCmd and hubChecksums[i] == (transmittedChecksum ^ (commandCounter & (1 << i))):
                    transmissionCheck |= (1 << i)
                    commandCounter ^= (1 << i)
                    radio.broadcast([bytearray([commandCounter]) + transmittedCommand[1:]])
                elif hubChecksums[i] == transmittedChecksum:
                    transmissionCheck |= (1 << i)    
    if not (transmissionCheck & 0x7e) == 0x7e:
        return
    if transmittedCommand[0] == _CMD_ANGLE:
        motorAngles = getEvolvedMotorAngles()
        if not motorAngles:
            return
        targetAngles = unpack_from('<12h', transmittedCommand, 1)
        #print("motorA", motorAngles, "targetA", targetAngles)
        for i in range(12):
            diff = 0.1*motorAngles[i] - targetAngles[i]
            if diff*diff > 200:
                return
    popQueueIfEqual(transmittedCommand)
    if len(executionQueue) == 0:
        sendCommand(pack('<3B11h',_CMD_SUBCMD, _SUBCMD_WAIT,0,0,0, 0,0,0, 0,0,0, 0,0,0))


def popQueueIfEqual(data):
    global executionQueue
    if len(executionQueue):
        slotId = executionQueue[0]
        command = commandStorage[slotId][5:]
        if command == data or command[0] == _CMD_EMPTY:
            executionQueue.pop(0)


def getCommand():
    global buttonMode, selection, loopCounter, selectedSpeed, startMovePositions, selectedSlot, selectedName, executionQueue, showSelection
    pressed = hub.buttons.pressed()
    showSelection = True
    #print("button mode is", buttonMode, selection)
    if buttonMode == _BUTTON_IDLE:
        if pressed == {Button.CENTER}:
            executeCommand(getSpeedCmd(0, 0))
            executionQueue = []
            hub.speaker.beep(1000, 20)
            buttonMode = _BUTTON_ACTIVE
            selection = _SELECT_RETURN
        else:
            receive = None
            try:
                receive = radio.observe(0)
            except:
                pass
            if receive and updateCurrentCommand(receive):
                executeCommand(hubSensorData[0])
            if len(executionQueue):
                slotId = executionQueue[0]
                command = commandStorage[slotId][5:]
                executeCommand(command)
    elif buttonMode == _BUTTON_ACTIVE:
        if pressed:
            loopCounter = 0
        else:
            buttonMode = _BUTTON_SELECT
    elif buttonMode == _BUTTON_INACTIVE:
        if pressed == {Button.CENTER}:
            loopCounter = 0
        else:
            buttonMode = _BUTTON_IDLE
    elif buttonMode == _BUTTON_SELECT:
        if not pressed:
            startMovePositions = None
        if pressed == {Button.CENTER}:
            selectedName = None
            if selection == _SELECT_SHUTDOWN:
                executeCommand(_CMD_SHUTDOWN_PACK)
            elif selection == _SELECT_TARGET:
                executionQueue = [selectedSlot]
            buttonMode = _BUTTON_INACTIVE
        elif pressed == {Button.LEFT}:
            if(selection > 0):
                selection -= 1
            else:
                selection = 9
            buttonMode = _BUTTON_ACTIVE
        elif pressed == {Button.RIGHT}:
            if(selection < 9):
                selection += 1
            else:
                selection = 0
            buttonMode = _BUTTON_ACTIVE
        else:
            pitch, roll = hub.imu.tilt()
            if(selection == 0):
                if pressed == {Button.BLUETOOTH, Button.LEFT} or pressed == {Button.BLUETOOTH, Button.RIGHT} or pressed == {Button.BLUETOOTH}:
                    selectedSpeed = 1000
                    moveSpeed = [0,0,0]
                    if Button.RIGHT in pressed:
                        moveSpeed[1] = 1
                    elif Button.LEFT in pressed:
                        moveSpeed[1] = -1
                    if roll < -10:
                        moveSpeed[2] = 1
                    elif roll > 10:
                        moveSpeed[2] = -1
                    if pitch < -10:
                        moveSpeed[0] = -1
                    elif pitch > 10:
                        moveSpeed[0] = 1
                    return moveLegPositions(moveSpeed*4)
                elif pressed == {Button.BLUETOOTH, Button.CENTER}:
                    buttonMode = _BUTTON_ACTIVE
                    return flipBendDirection([0, 1, 2, 3])
                else:
                    selectedSpeed = 0
                    return executeCommand(getSpeedCmd(0, 0))
            elif(selection < 5):
                if pressed == {Button.BLUETOOTH, Button.LEFT} or pressed == {Button.BLUETOOTH, Button.RIGHT} or pressed == {Button.BLUETOOTH}:
                    selectedSpeed = 1000
                    moveSpeed = [0,0,0, 0,0,0, 0,0,0, 0,0,0]
                    if Button.RIGHT in pressed:
                        moveSpeed[3*selection - 2] = 1
                    elif Button.LEFT in pressed:
                        moveSpeed[3*selection - 2] = -1
                    if roll < -10:
                        moveSpeed[3*selection - 1] = 1
                    elif roll > 10:
                        moveSpeed[3*selection - 1] = -1
                    if pitch < -10:
                        moveSpeed[3*selection - 3] = -1
                    elif pitch > 10:
                        moveSpeed[3*selection - 3] = 1
                    return moveLegPositions(moveSpeed)
                elif pressed == {Button.BLUETOOTH, Button.CENTER}:
                    buttonMode = _BUTTON_ACTIVE
                    return flipBendDirection([selection - 1])
                elif roll < -8 or roll > 8:
                    selectedSpeed = 1000
                    selectedMotor = 1 + (selection + int(roll > 0)) % 2 + 3*(selection - 1)
                    displayAngle(selectedMotor)
                    if roll*roll > 15*15: 
                        selectedSpeed = getBoundSpeed(pitch*30)
                        return executeCommand(getSpeedCmd(selectedSpeed, selectedMotor))
                else:
                    selectedSpeed = 0
                    return executeCommand(getSpeedCmd(0, 0))
            elif(selection < 7):
                if pressed == {Button.BLUETOOTH, Button.LEFT} or pressed == {Button.BLUETOOTH, Button.RIGHT} or pressed == {Button.BLUETOOTH}:
                    selectedSpeed = 1000
                    rotationSpeed = [0,0,0]
                    if Button.RIGHT in pressed:
                        rotationSpeed[1] = 1
                    elif Button.LEFT in pressed:
                        rotationSpeed[1] = -1
                    if roll < -10:
                        rotationSpeed[0] = 1
                    elif roll > 10:
                        rotationSpeed[0] = -1
                    if pitch < -10:
                        rotationSpeed[2] = -1
                    elif pitch > 10:
                        rotationSpeed[2] = 1
                    rotMatrix = mat3_from_euler(*rotationSpeed)
                    motorAngles = getEvolvedMotorAngles()
                    pos = legPositionsFromMotorAngles(motorAngles)
                    dogPos = dogPositionFromMotorAngles(motorAngles)
                    if None in dogPos or None in pos:
                        return
                    dest = pos.copy()
                    for i in range(4):
                        [dest[3*i], dest[3*i + 1], dest[3*i + 2]] = vec3_rotate([pos[3*i] - dogPos[0], pos[3*i + 1] - dogPos[1], pos[3*i + 2] - dogPos[2]], rotMatrix)
                    moveSpeed = [0,0,0, 0,0,0, 0,0,0, 0,0,0]
                    for i in range(12):
                        moveSpeed[i] = dest[i] + dogPos[i % 3] - pos[i]
                    return moveLegPositions(moveSpeed)
                elif pressed == {Button.BLUETOOTH, Button.CENTER}:
                    buttonMode = _BUTTON_ACTIVE
                    return flipBendDirection([2*(selection - 5), 2*(selection - 5) + 1])
                elif roll < -8 or roll > 8:
                    selectedMotor = 3*int(roll > 0)+  6*(selection - 5)
                    selectedSpeed = 1000
                    displayAngle(selectedMotor)
                    if roll*roll > 15*15:
                        selectedSpeed = getBoundSpeed(pitch*30)
                        return executeCommand(getSpeedCmd(selectedSpeed, selectedMotor))
                else:
                    selectedSpeed = 0
                    return executeCommand(getSpeedCmd(0, 0))
            elif(selection == _SELECT_RETURN):
                if(pressed == {Button.BLUETOOTH}):
                    executeCommand(pack('<3B11h',_CMD_SUBCMD, _SUBCMD_SYNC,0,0,0, 0,0,0, 0,0,0, 0,0,0))
                    selectedSpeed = 1000
                    buttonMode = _BUTTON_ACTIVE
                else:
                    selectedSpeed = 0
            elif(selection == _SELECT_TARGET):
                if roll*roll > 15*15:
                    val = max(selectedSpeed, 100*floor((abs(roll) - 7)/8))
                    if val != selectedSpeed and val < 1700:
                        selectedSpeed = val
                        loopCounter = 250
                        if roll < 0:
                            selectedSpeed += 1
                        hub.speaker.beep(300 + 0.2*val, 10)
                    displaySelectHex(selectedSpeed)
                elif selectedSpeed > 99:
                    if selectedSpeed % 100:
                        if Button.BLUETOOTH in pressed:
                            currentChar = ord(selectedName[-1])
                            currentChar = (currentChar & 0x0F) + int(0x10*0.01*(selectedSpeed - 101))
                            replaceLastChar(currentChar)
                        else:
                            selectedSlot = (selectedSlot & 0x0F) + int(0x10*0.01*(selectedSpeed - 101))
                    else:
                        if Button.BLUETOOTH in pressed:
                            currentChar = ord(selectedName[-1])
                            currentChar = (currentChar & 0xF0) + int(0.01*selectedSpeed - 1)
                            replaceLastChar(currentChar)
                        else:
                            selectedSlot = (selectedSlot & 0xF0) + int(0.01*selectedSpeed - 1)
                    selectedSpeed = 0
                    # print("selected slot", hex(selectedSlot))
                    hub.speaker.beep(300, 20)
                elif pitch < -15:
                    displaySlotName(selectedSlot)
                elif pitch > 15:
                    displayHex(selectedSlot)
                elif Button.BLUETOOTH in pressed:
                    if not selectedName:
                        selectedName = "\x02"
                    currentChar = ord(selectedName[-1])
                    showSelection = False
                    if len(selectedName) == 1:
                        hub.display.icon(_LEDCMDICONS[currentChar])
                    elif len(selectedName) < 7:
                        hub.display.char(chr(currentChar))
                    else:
                        displayHex(currentChar)
                    if pressed == {Button.BLUETOOTH, Button.CENTER}:
                        if len(selectedName) == 0 and ord(selectedName[0]) == _CMD_EMPTY:
                            selectedName = None
                            commandStorage[selectedSlot] = pack('<5sB12h', "\x00\x00\x00\x00\x00", _CMD_EMPTY, *[0]*12)
                            hub.speaker.beep(20, 20)
                            hub.speaker.beep(200, 20)
                            hub.speaker.beep(500, 20)
                            hub.speaker.beep(600, 20)
                            buttonMode = _BUTTON_ACTIVE
                            print(commandStorage)
                            return
                        elif len(selectedName) == 6 and ord(selectedName[0]) == _CMD_ANGLE:
                            motorAngles = getEvolvedMotorAngles()
                            if None in motorAngles:
                                hub.speaker.beep(20, 400)
                                buttonMode = _BUTTON_ACTIVE
                                selectedName = None
                                return
                            else:
                                for i in range(12):
                                    motorAngles[i] = motorAngles[i]//10
                                commandStorage[selectedSlot] = pack('<5sB12h', selectedName[1:], ord(selectedName[0]), *motorAngles)
                                hub.speaker.beep(600, 20)
                                hub.speaker.beep(500, 20)
                                hub.speaker.beep(200, 20)
                                hub.speaker.beep(20, 20)
                                buttonMode = _BUTTON_ACTIVE
                                selectedName = None
                                print(commandStorage)
                                return
                        elif len(selectedName) == 30:
                            commandStorage[selectedSlot] = pack('<5sB24s', selectedName[1:], ord(selectedName[0]), selectedName[6:])
                            hub.speaker.beep(600, 20)
                            hub.speaker.beep(500, 20)
                            hub.speaker.beep(200, 20)
                            hub.speaker.beep(20, 20)
                            buttonMode = _BUTTON_ACTIVE
                            selectedName = None
                            print(commandStorage)
                            return
                        else:
                            if len(selectedName) < 6:
                                selectedName += "A"
                            else:
                                selectedName += "\x00"
                            hub.speaker.beep(300, 20)
                            wait(200)
                            return
                    elif pressed == {Button.BLUETOOTH, Button.RIGHT}:
                        currentChar += 1
                        hub.speaker.beep(10, 10)
                        wait(200)
                    elif pressed == {Button.BLUETOOTH, Button.LEFT}:
                        currentChar -= 1
                        hub.speaker.beep(10, 10)
                        wait(200)
                    replaceLastChar(currentChar)
                    # print("name is", selectedName)
            else:
                selectedSpeed = 0
                selectedName = None


def replaceLastChar(char):
    global selectedName
    if len(selectedName) == 1:
        if char > 3:
            char = 0
        elif char < 0:
            char = 3
    elif len(selectedName) < 7:
        if char > 0x7E:
            char = 0x20
        elif char < 0x20:
            char = 0x7E
    else:
        if char > 0xFF:
            char = 0
        elif char < 0:
            char = 0xFF
    selectedName = selectedName[:-1] + chr(char)


def displayHex(number):
    global showSelection
    showSelection = False
    first = number // 0x10
    second = number & 0x0F
    leds = _NUMBERS[first] + [[0,0,0,0,0]] + _NUMBERS[second]
    hub.display.icon(100*Matrix(leds).T)


def displaySelectHex(speed):
    global showSelection
    if loopCounter < 250 or loopCounter > 750:
        showSelection = True
    else:
        showSelection = False
        _char = 0
        if speed % 100:
            _char = (speed - 101)//100
        else:
            _char = speed//100 - 1
        hub.display.char("{:01X}".format(_char))


def displaySlotName(slot):
    global showSelection
    showSelection = False
    if commandStorage[slot][5] == _CMD_EMPTY:
        hub.display.icon(_LEDCMDICONS[_CMD_EMPTY])
    else:
        if loopCounter == 0:
            hub.speaker.beep(100, 10)
        if loopCounter % 200 > 190:
            hub.display.off()
        else:
            _name = unpack_from('<5s',commandStorage[slot])[0]
            _char = chr(_name[loopCounter//200])
            hub.display.char(_char)
        wait(2)


def displayAngle(selectedMotor):
    global showSelection
    if loopCounter < 250 or loopCounter > 750:
        showSelection = True
        return
    elif loopCounter < 550 or loopCounter > 700:
        showSelection = False
        motorAngles = getEvolvedMotorAngles()
        angle = legAnglesFromMotorAngles(motorAngles)[selectedMotor]
        if not angle:
            hub.display.icon(_LEDCMDICONS[_CMD_EMPTY])
            return
        if loopCounter < 550:
            hub.display.number(round(angle*180/pi))
            return
        else:
            tilt = legAnglesFromAccelerations(getDogAcceleration(), getTopAccelerations(), getBottomAccelerations())
            if not tilt:
                hub.display.icon(_LEDCMDICONS[_CMD_EMPTY])
                return
            hub.display.number(round((angle - tilt[selectedMotor])*180/pi))
            return
    else:
        showSelection = False
        hub.display.off()


def setLedColor():
    global loopCounter
    h = 0
    s = 100
    v = 0
    if(loopCounter < 10 or loopCounter > 990):
        v = 100
        s = 0
    elif(loopCounter < 15 or loopCounter > 985):
        v = 20
        s = 0
    else:
        v = 20 + 2e-4*(500 - loopCounter)**2
    if(status & 0b01111111 == 0b00100001):
        h = 240
    elif(status & 0b01111111 == 0b00000001):
        h = 160
    elif(status & 0b01000000 == 0b01000000): #selected
        if(selectedSpeed == 0):
            h = 60
        else:
            h = 300
            v = 0.1*abs(selectedSpeed)
    hub.light.on(Color(h, s, v))
    if showSelection:
        if(status & 0b01000000 == 0b01000000): #selected
            hub.display.icon(_LEDSELECTICONS[selection]*(0.5 + 2e-6*(500 - loopCounter)**2))
        else:
            _matrix = 0.4*_LEDSELECTICONS[0]
            _ts = time.time()
            for i in range(7):
                _dt = _ts - hubTimestamps[i]
                _matrix += 0.999**_dt*_LEDSELECTICONS[i]
            hub.display.icon(_matrix)
    loopCounter = (loopCounter + 1) % 1000


def sendCommand(command):
    global transmittedCommand, transmittedChecksum, commandCounter, transmissionCheck
    if transmittedCommand == command:
        return
    cmd = command[0]
    if cmd == _CMD_SUBCMD:
        radio.broadcast([bytearray([commandCounter]) + command[1:]])
    elif cmd == _CMD_SPEED:
        radio.broadcast([True, command[1:]])
        commandCounter = 0
    elif cmd == _CMD_ANGLE:
        radio.broadcast([False, command[1:]])
        commandCounter = 0
    transmittedCommand = command
    transmissionCheck = 0
    checksum = cmd
    for i in range(1, 25):
        checksum ^= command[i]
    transmittedChecksum = checksum


sendCommand(pack('<3B11h',_CMD_SUBCMD, _SUBCMD_WAIT,0,0,0, 0,0,0, 0,0,0, 0,0,0))
while(True):
    getSensorData()
    getCommand()
    getStatus()
    setLedColor()
