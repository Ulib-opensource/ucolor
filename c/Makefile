CC ?= cc
CFLAGS ?= -O2 -g
CPPFLAGS += -D_POSIX_C_SOURCE=200809L -Iinclude -Isrc -Itests
WARNFLAGS = -Wall -Wextra -Wpedantic -Werror
LDLIBS += -lm

BUILD_DIR ?= build
TEST_BIN = $(BUILD_DIR)/test_ucolor
LIB_SOURCES = src/color.c src/terminal.c src/text.c src/css.c
TEST_SOURCES = tests/test_main.c tests/test_parity.c

.PHONY: all test clean

all: $(TEST_BIN)

$(TEST_BIN): $(LIB_SOURCES) $(TEST_SOURCES) include/ucolor.h src/internal.h tests/java_cases.inc tests/java_css_colors.inc
	@mkdir -p $(BUILD_DIR)
	$(CC) -std=c11 $(WARNFLAGS) $(CPPFLAGS) $(CFLAGS) $(LIB_SOURCES) $(TEST_SOURCES) $(LDLIBS) -o $@

test: $(TEST_BIN)
	./$(TEST_BIN)

clean:
	rm -rf $(BUILD_DIR)
