#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char **argv) {
  if (argc != 3) return 2;
  if (strcmp(argv[1], "careful") == 0) {
    struct stat value;
    return stat(argv[2], &value) == 0 ? 0 : 3;
  }
  int fd = open(argv[2], O_RDONLY);
  if (fd < 0) return 4;
  unsigned char buffer[16384];
  while (read(fd, buffer, sizeof(buffer)) > 0) {}
  close(fd);
  return 0;
}
