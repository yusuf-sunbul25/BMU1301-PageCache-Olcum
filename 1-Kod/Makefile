# BMU1301 Dönem Projesi No 005 - Page Cache'i Ölç
CC      ?= gcc
CFLAGS  ?= -O2 -Wall -Wextra -std=gnu11
BIN     := bin/pcbench bin/memhog

all: $(BIN)

bin/%: src/%.c
	@mkdir -p bin
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -rf bin

.PHONY: all clean
