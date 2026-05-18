import os
import sys
import socket

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from common.packet import *
# 从 packet.py 文件中导入所有函数、变量、常量。

SERVER_PORT=6968

BLOCK_SIZE=512
TIMEOUT=3
MAX_RETRY=5

BASE_DIR = os.path.join(os.path.dirname(__file__), "client_files")

def safe_filename(filename):
    name = os.path.basename(filename)
    if name == " ":
        return name

    return name

def download_file(server_ip,filename):
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)

    filename=safe_filename(filename)

    if filename == "":
        print("filename cannot be empty")
        return

    save_path=os.path.join(BASE_DIR,filename)

    client_socket=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(TIMEOUT)

    server_address=(server_ip,SERVER_PORT)

    rrq_packet=make_rrq(filename)

    expected_block=1
    last_packet=rrq_packet

    f = None
    retry_count=0

    client_socket.sendto(rrq_packet,server_address)
    print("发送 RRQ,请求下载",filename)

    while True:
        try:
            packet,address=client_socket.recvfrom(1024)
        except socket.timeout:
            retry_count=retry_count+1

            if retry_count > MAX_RETRY:
                print("超时次数过多,请重新下载")
                if f is not None:
                    f.close()
                    os.remove(save_path)
                client_socket.close()
                return

            client_socket.sendto(last_packet,server_address)
            print("等待DATA超时,重发上一包")
            continue

        opcode = get_opcode(packet)

        if opcode == OP_DATA:
            data_opcode,block_number,data=parse_data(packet)

            if block_number == expected_block:
                if f is None:
                    try:
                        f = open(save_path, "wb")
                    except:
                        print("本地文件无法创建")
                        client_socket.close()
                        return
                f.write(data)

                ack_packet=make_ack(block_number)
                client_socket.sendto(ack_packet,address)

                last_packet=ack_packet
                retry_count=0

                print("收到DATA：",block_number,"大小：",len(data))
                print("发送ACK：",block_number)

                if(len(data)<BLOCK_SIZE):
                    print("文件下载完成,保存在:",save_path)
                    break

                expected_block=expected_block+1

            elif block_number == expected_block-1:
                ack_packet=make_ack(block_number)
                client_socket.sendto(ack_packet,address)
                print("收到重复的DATA，重发ACK：",block_number)

        elif opcode == OP_ERROR:
            error_opcode,error_code,message=parse_error(packet)
            print("服务器返回错误:",message)
            if f is not None:
                f.close()
                os.remove(save_path)
            break

        else:
            print("收到非法的报文")
            break

    if f is not None:
        f.close()
    client_socket.close()

def upload_file(server_ip,filename):
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)

    filename=safe_filename(filename)

    if filename == "":
        print("filename cannot be empty")
        return

    file_path=os.path.join(BASE_DIR,filename)

    if not os.path.exists(file_path):
        print("本地文件不存在:",file_path)
        return

    client_socket=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(TIMEOUT)
    server_address=(server_ip,SERVER_PORT)

    wrq_packet=make_wrq(filename)
    last_packet=wrq_packet

    retry_count=0
    client_socket.sendto(wrq_packet,server_address)
    print("发送WRQ，请求上传:",filename)

    while True:
        try:
            packet,address=client_socket.recvfrom(1024)
        except socket.timeout:
            retry_count=retry_count+1

            if retry_count > MAX_RETRY:
                print("等待ACK 0超时次数过多,上传失败")
                client_socket.close()
                return

            client_socket.sendto(last_packet,server_address)
            print("等待ACK 0超时,重发WRQ")
            continue

        opcode = get_opcode(packet)

        if opcode == OP_ACK:
            ack_opcode,ack_block=parse_ack(packet)

            if ack_block ==0:
                print("收到ACK 0，开始上传文件")
                break

        elif opcode == OP_ERROR:
            error_opcode,error_code,message=parse_error(packet)
            print("服务器返回错误:",message)
            client_socket.close()
            return

    try:
        f=open(file_path,"rb")
    except:
        print("本地文件无法打开")
        client_socket.close()
        return

    block_number=1

    while True:
        data=f.read(BLOCK_SIZE)

        data_packet=make_data(block_number,data)

        retry_count=0
        ack_ok=False

        while retry_count < MAX_RETRY:
            client_socket.sendto(data_packet,server_address)
            print("发送DATA：",block_number,"大小:",len(data))

            try:
                packet,address=client_socket.recvfrom(1024)
            except socket.timeout:
                retry_count=retry_count+1
                print("等待ACK超时,重传DATA：",block_number)
                continue

            opcode = get_opcode(packet)

            if opcode == OP_ACK:
                ack_opcode,ack_block=parse_ack(packet)

                if ack_block==block_number:
                    print("收到ACK：",ack_block)
                    ack_ok=True
                    break

            elif opcode == OP_ERROR:
                error_opcode,error_code,message=parse_error(packet)
                print("服务器返回错误：",message)
                f.close()
                client_socket.close()
                return

        if ack_ok==False:
            print("重传次数过多,上传失败")
            f.close()
            client_socket.close()
            return

        if len(data) < BLOCK_SIZE:
            print("上传完成")
            break

        block_number=block_number+1

    f.close()
    client_socket.close()

def show_usage():
    print("用法：")
    print("下载文件：python tftp_client.py get 服务器IP 文件名")
    print("上传文件：python tftp_client.py put 服务器IP 文件名")
    print("")
    print("例子：")
    print("python tftp_client.py get 127.0.0.1 test.txt")
    print("python tftp_client.py put 127.0.0.1 upload.txt")

if len(sys.argv) != 4: #sys.argv 是 Python 用来接收命令行参数的列表。
    show_usage()
else:
    command = sys.argv[1]
    server_ip = sys.argv[2]
    filename = sys.argv[3]

    if command == "get":
        download_file(server_ip, filename)

    elif command == "put":
        upload_file(server_ip, filename)

    else:
        show_usage()


