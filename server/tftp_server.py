import socket
import os #用于处理文件路径、文件名、文件是否存在等。
import sys #用于修改 Python 的模块搜索路径。

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from common.packet import *
# 从 packet.py 文件中导入所有函数、变量、常量。

SERVER_IP="0.0.0.0"
SERVER_PORT=6968

BLOCK_SIZE=512 #每个DATA数据包最大为512字节
TIMEOUT=3 #最多等待3秒
MAX_RETRY=5 #最多重传5次

BASE_DIR = os.path.join(os.path.dirname(__file__), "server_files")

#防止客户端乱传文件路径
def safe_filename(filename):
    name = os.path.basename(filename)
    #只取文件名，不要前面的路径
    ## os.path.basename("../../test/hello.txt")
    ## 结果是hello.txt
    if name == " ":
        return " "
    return name

#发送错误包
def send_error(sock,client_address,error_code,message):
    error_packet=make_error(error_code,message)
    sock.sendto(error_packet,client_address)
    # 你给我一个 socket，我就用这个 socket 发错误包。

#处理RRQ下载请求
def handle_rrq(sock,client_address,filename):
    filename=safe_filename(filename)
    if filename == " ":
        send_error(sock,client_address,ERROR_ILLEGAL_OPERATION,"Invalid filename")
        return

    file_path=os.path.join(BASE_DIR,filename)

    if not os.path.exists(file_path):
        send_error(sock,client_address,ERROR_FILE_NOT_FOUND,"File not found")
        print("文件不存在:",file_path)
        return

    print("客户端请求下载:",filename)

    try:
        f=open(file_path,"rb")
    except:
        send_error(sock,client_address,ERROR_ACCESS_VIOLATION,"Cannot open file")
        return

    block_number=1
    while True:
        data=f.read(BLOCK_SIZE)
        data_packet=make_data(block_number,data)
        retry_count=0
        ack_ok=False
        while retry_count < MAX_RETRY:
            sock.sendto(data_packet,client_address)
            print("发送DATA，块编号:",block_number,"大小:",len(data))
            try:
                packet,address=sock.recvfrom(1024)
            except socket.timeout:
                retry_count=retry_count+1
                print("等待ACK超时,重传第",block_number,"块")
                continue

            if address != client_address:
                continue

            opcode=get_opcode(packet)

            if opcode==OP_ACK:
                ack_opcode,ack_block=parse_ack(packet)

                if ack_block==block_number:
                    print("收到ACK",ack_block)
                    ack_ok=True
                    break

            elif opcode==OP_ERROR:
                error_opcode,error_code,message=parse_error(packet)
                print("客户端返回错误",message)
                f.close()
                return

        if ack_ok==False:
            print("重传次数过多，下载失败")
            f.close()
            return

        if len(data)<BLOCK_SIZE:
            print("文件下载传输完成")
            break

        block_number=block_number+1

    f.close()

# 处理WRQ上传请求
def handle_wrq(sock,client_address,filename):
    filename=safe_filename(filename)
    if filename == " ":
        send_error(sock,client_address,ERROR_ILLEGAL_OPERATION,"Invalid filename")
        return

    file_path=os.path.join(BASE_DIR,filename)
    print("客户端请求上传文件:",filename)

    f = None
    expected_block=1
    last_block=make_ack(0)

    sock.sendto(last_block,client_address)
    print("发送ACK0，允许客户端开始上传文件")

    while True:
        retry_count=0
        data_ok=False

        while retry_count < MAX_RETRY:
            try:
                packet,address=sock.recvfrom(1024)
            except socket.timeout:
                retry_count=retry_count+1
                sock.sendto(last_block,client_address)
                print("等待DATA超时,重发上一个ACK")
                continue

            if address != client_address:
                continue

            opcode=get_opcode(packet)

            if opcode==OP_DATA:
                data_opcode,block_number,data=parse_data(packet)

                if block_number==expected_block:
                    if f is None:
                        try:
                            f = open(file_path, "wb")
                        except:
                            send_error(sock, client_address, ERROR_ACCESS_VIOLATION, "Cannot create file")
                            return

                    f.write(data)

                    ack_packet=make_ack(block_number)
                    sock.sendto(ack_packet,client_address)

                    last_block=ack_packet
                    data_ok=True

                    if len(data)<BLOCK_SIZE:
                        print("文件上传完成")
                        f.close()
                        return

                    expected_block+=1
                    break

                elif block_number==expected_block-1:
                    sock.sendto(last_block,client_address)
                    print("收到重复DATA，重发ACK：",block_number)

            elif opcode == OP_ERROR:
                error_opcode,error_code,message=parse_error(packet)
                print("客户端返回错误:",message)
                if f is not None:
                    f.close()
                    os.remove(file_path)
                return

        if data_ok==False:
            print("重传次数过多,上传失败")
            if f is not None:
                f.close()
                os.remove(file_path)
            return

#服务端启动
def start_server():
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)

    server_sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    server_sock.bind((SERVER_IP,SERVER_PORT))
    server_sock.settimeout(TIMEOUT)

    print("TFTP 服务器启动")
    print("监听端口:",SERVER_PORT)
    print("服务器文件目录:",BASE_DIR)

    while True:
        try:
            packet,client_address=server_sock.recvfrom(1024)
        except socket.timeout:
            continue

        op_code=get_opcode(packet)

        if op_code==OP_RRQ:
            request_opcode,filename,mode=parse_request(packet)
            handle_rrq(server_sock,client_address,filename)
        elif op_code==OP_WRQ:
            request_opcode,filename,mode=parse_request(packet)
            handle_wrq(server_sock,client_address,filename)
        else:
            send_error(server_sock,client_address,ERROR_ILLEGAL_OPERATION,"Illegal operation")

if __name__ == "__main__":
    start_server()