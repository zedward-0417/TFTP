import socket
client_socket=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
server_ip="127.0.0.1" #表示本机
server_port=6969
message=input("请输入要发送的内容")
client_socket.sendto(message.encode(),(server_ip,server_port))
data,server_address=client_socket.recvfrom(1024)
print("服务器回复",data.decode())
print("服务器地址",server_address)
client_socket.close()