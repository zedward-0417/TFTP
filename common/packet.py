import struct

#TFTP的操作码
OP_RRQ=1
OP_WRQ=2
OP_DATA=3
OP_ACK=4
OP_ERROR=5

#错误码
ERROR_FILE_NOT_FOUND=1
ERROR_ACCESS_VIOLATION=2
ERROR_ILLEGAL_OPERATION=4

#获取操作码
def get_opcode(packet):
    if len(packet)<2:
        return -1
    opcode=struct.unpack("!H",packet[0:2])[0]
    return opcode

#RRQ下载请求包
def make_rrq(filename):
    opcode=struct.pack("!H",OP_RRQ)
    filename_bytes=filename.encode()
    mode_bytes="octet".encode()
    packet=opcode+filename_bytes+b"\0"+mode_bytes+b"\0"
    return packet

#WRQ上传请求包
def make_wrq(filename):
    opcode=struct.pack("!H",OP_WRQ)
    filename_bytes=filename.encode()
    mode_bytes="octet".encode()
    packet=opcode+filename_bytes+b"\0"+mode_bytes+b"\0"
    return packet

#DATA数据包
def make_data(block_number,data):
    opcode=struct.pack("!H",OP_DATA)
    block=struct.pack("!H",block_number)
    packet=opcode+block+data
    return packet

#ACK确认包
def make_ack(block_number):
    opcode=struct.pack("!H",OP_ACK)
    block=struct.pack("!H",block_number)
    packet=opcode+block
    return packet

#ERROR错误包
def make_error(error_code,message):
    opcode=struct.pack("!H",OP_ERROR)
    code=struct.pack("!H",error_code)
    message_bytes=message.encode()
    packet=opcode+code+message_bytes+b"\0"
    return packet

#解析请求包
def parse_request(packet):
    opcode=get_opcode(packet)
    body=packet[2:]
    parts=body.split(b"\0")
    if len(parts)<2:
        return opcode,","
    filename=parts[0].decode()
    mode=parts[1].decode()
    return opcode,filename,mode

#解析数据包
def parse_data(packet):
    opcode=get_opcode(packet)
    if(len(packet)<4):
        return opcode,-1,b""
    block_number=struct.unpack("!H",packet[2:4])[0]
    data=packet[4:] ##不确定传过来的数据是什么,所以不能随便解码
    return opcode,block_number,data

#解析ACK确认包
def parse_ack(packet):
    opcode=get_opcode(packet)
    if(len(packet)<4):
        return opcode,-1
    block_number=struct.unpack("!H",packet[2:4])[0]
    return opcode,block_number

#解析ERROR错误包
def parse_error(packet):
    opcode=get_opcode(packet)
    if(len(packet)<4):
        return opcode,-1,b""
    error_code=struct.unpack("!H",packet[2:4])[0]
    message_bytes=packet[4:]
    if message_bytes.endswith(b"\0"):
        message_bytes=message_bytes[:-1]

    message=message_bytes.decode()
    return opcode,error_code,message