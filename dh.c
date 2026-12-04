#include <stdio.h>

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

int main(void) {
    const int p = 23;
    const int g = 5;
    const int alice_secret = 6;
    const int bob_secret = 15;
    // Ноль означает, что соответствующее открытое значение ещё не получено.
    int received_by_bob = 0;
    int received_by_alice = 0;
    int cmd;

    while ((cmd = read_command()) != EOF) {
        if (cmd == 'a') {
            received_by_bob = mod_power(g, alice_secret, p);
            printf("Алиса передала %d\n", received_by_bob);
        } else if (cmd == 'b') {
            received_by_alice = mod_power(g, bob_secret, p);
            printf("Боб передал %d\n", received_by_alice);
        } else if (cmd == 'k') {
            if (received_by_bob && received_by_alice) {
                int alice_key = mod_power(received_by_alice, alice_secret, p);
                int bob_key = mod_power(received_by_bob, bob_secret, p);
                printf("Ключ Алисы: %d, ключ Боба: %d\n", alice_key, bob_key);
            } else if (received_by_bob) {
                puts("Нет значения Боба");
            } else if (received_by_alice) {
                puts("Нет значения Алисы");
            } else {
                puts("Нет обоих значений");
            }
        } else if (cmd == 's') {
            printf("Передано: A=%d, B=%d\n", received_by_bob, received_by_alice);
        } else {
            printf("Неизвестная команда\n");
        }
        fflush(stdout);
    }

    return ferror(stdin) ? 1 : 0;
}
