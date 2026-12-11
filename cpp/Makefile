CC ?= cc
CXX ?= c++
AR ?= ar
CFLAGS ?= -O2 -g
CXXFLAGS ?= -O2 -g
CPPFLAGS += -D_POSIX_C_SOURCE=200809L -Iinclude -I../c/include -I../c/src
C_WARNFLAGS = -Wall -Wextra -Wpedantic -Werror
CXX_WARNFLAGS = -std=c++17 -Wall -Wextra -Wpedantic -Werror
LDLIBS += -lm

BUILD_DIR ?= build
LIBRARY = $(BUILD_DIR)/libucolor_cpp.a
TEST_BIN = $(BUILD_DIR)/test_ucolor_cpp
C_SOURCES = ../c/src/color.c ../c/src/terminal.c ../c/src/text.c ../c/src/css.c
C_OBJECTS = $(addprefix $(BUILD_DIR)/c/,$(notdir $(C_SOURCES:.c=.o)))
CPP_OBJECTS = $(BUILD_DIR)/src/ucolor.o
TEST_OBJECT = $(BUILD_DIR)/tests/test_ucolor.o

.PHONY: all test clean

all: $(LIBRARY)

$(BUILD_DIR)/c/%.o: ../c/src/%.c ../c/src/internal.h ../c/include/ucolor.h
	@mkdir -p $(dir $@)
	$(CC) -std=c11 $(C_WARNFLAGS) $(CPPFLAGS) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/src/ucolor.o: src/ucolor.cpp include/ucolor/ucolor.hpp ../c/include/ucolor.h ../c/src/css_colors.inc
	@mkdir -p $(dir $@)
	$(CXX) $(CXX_WARNFLAGS) $(CPPFLAGS) $(CXXFLAGS) -c $< -o $@

$(LIBRARY): $(C_OBJECTS) $(CPP_OBJECTS)
	@mkdir -p $(dir $@)
	$(AR) rcs $@ $^

$(TEST_OBJECT): tests/test_ucolor.cpp include/ucolor/ucolor.hpp ../c/include/ucolor.h
	@mkdir -p $(dir $@)
	$(CXX) $(CXX_WARNFLAGS) $(CPPFLAGS) $(CXXFLAGS) -c $< -o $@

$(TEST_BIN): $(TEST_OBJECT) $(LIBRARY)
	$(CXX) $(CXX_WARNFLAGS) $(CXXFLAGS) $^ $(LDLIBS) -o $@

test: $(TEST_BIN)
	./$(TEST_BIN)
	$(MAKE) -C ../c test

clean:
	rm -rf $(BUILD_DIR)
