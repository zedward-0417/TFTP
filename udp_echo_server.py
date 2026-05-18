import socket
server_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_ip="0.0.0.0"
server_port=6969
server_sock.bind((server_ip, server_port))
print("UDP服务器已经启动,等待客户端发送信息......","ip地址为:",server_ip,"端口号为:",server_port )
while True:
    data, addr_client=server_sock.recvfrom(1024)
    print("接收到客户端发送的消息:",data.decode())
    print("客户端的地址为:",addr_client)
    server_sock.sendto(data, addr_client)
