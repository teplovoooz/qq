#include <stdio.h>
#include <string.h>

// Параметры учебного примера из отчёта.
static const int p = 23;
static const int g = 5;
static const int alice_secret = 6;
static const int bob_secret = 15;

struct Exchange {
    int a;  // Значение Алисы, полученное Бобом. До передачи равно 0.
    int b;  // Значение Боба, полученное Алисой. До передачи равно 0.
};

// Одна строка ввода — одна команда.
static int read_command(void) {
    int cmd = getchar();
    if (cmd == EOF || cmd == '\n') {
        return cmd;
    }

    int ch = getchar();
    if (ch == '\r') {
        ch = getchar();
    }
    while (ch != '\n' && ch != EOF) {
        cmd = '?';
        ch = getchar();
    }
    return cmd;
}

static int mod_power(int base, int exponent, int modulus) {
    int result = 1;
    for (int i = 0; i < exponent; i++) {
        result = result * base % modulus;
    }
    return result;
}

enum Fault { NORMAL, WRONG_KEY, LOSE_B, REPEAT_KEY };

static void print_keys(struct Exchange exchange, enum Fault fault) {
    if (exchange.a == 0 && exchange.b == 0) {
        puts("Нет обоих значений");
    } else if (exchange.a == 0) {
        puts("Нет значения Алисы");
    } else if (exchange.b == 0) {
        puts("Нет значения Боба");
    } else {
        // Каждый возводит значение партнёра в свою секретную степень.
        int alice_key = mod_power(exchange.b, alice_secret, p);
        int bob_key = mod_power(exchange.a, bob_secret, p);
        if (fault == WRONG_KEY) {
            bob_key += 1;
        }
        printf("Ключ Алисы: %d, ключ Боба: %d\n", alice_key, bob_key);
    }
}

int main(int argc, char *argv[]) {
    enum Fault fault = NORMAL;
    if (argc == 3 && strcmp(argv[1], "--fault") == 0) {
        if (strcmp(argv[2], "wrong-key") == 0) {
            fault = WRONG_KEY;
        } else if (strcmp(argv[2], "lose-b") == 0) {
            fault = LOSE_B;
        } else if (strcmp(argv[2], "repeat-key") == 0) {
            fault = REPEAT_KEY;
        } else {
            fputs("Неизвестный дефект\n", stderr);
            return 1;
        }
    } else if (argc != 1) {
        fputs("dh [--fault wrong-key|lose-b|repeat-key]\n", stderr);
        return 1;
    }

    struct Exchange exchange = {0, 0};
    int key_used = 0;
    int cmd = read_command();

    while (cmd != EOF) {
        if (cmd == 'a') {
            if (fault == LOSE_B && exchange.a == 0) {
                exchange.b = 0;
            }
            exchange.a = mod_power(g, alice_secret, p);
            printf("Алиса передала %d\n", exchange.a);
        } else if (cmd == 'b') {
            exchange.b = mod_power(g, bob_secret, p);
            printf("Боб передал %d\n", exchange.b);
        } else if (cmd == 'k') {
            if (key_used) {
                puts("Ключ уже использован");
            } else {
                print_keys(exchange, fault);
                if (fault == REPEAT_KEY && exchange.a && exchange.b) {
                    key_used = 1;
                }
            }
        } else if (cmd == 's') {
            printf("Передано: A=%d, B=%d\n", exchange.a, exchange.b);
        } else {
            printf("Неизвестная команда\n");
        }
        fflush(stdout);
        cmd = read_command();
    }

    return ferror(stdin) ? 1 : 0;
}
