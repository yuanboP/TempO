#include "httplib.h"
#include <fstream>
#include <iostream>

int main(int argc, char **argv) {
  if (argc != 3) { return 2; }
  httplib::Server server;
  if (!server.set_mount_point("/", argv[1], {{"X-Mount-Test", "present"}})) { return 3; }
  int port = server.bind_to_any_port("127.0.0.1");
  if (port <= 0) { return 4; }
  std::ofstream port_file(argv[2]);
  port_file << port << std::endl;
  port_file.close();
  return server.listen_after_bind() ? 0 : 5;
}
