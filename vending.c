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

int main(void) {
    const int price = 30;
    const int coin = 10;
    int balance = 0;
    int cmd;

    while ((cmd = read_command()) != EOF) {
        if (cmd == 'c') {
            if (balance < price) {
                balance += coin;
                printf("Монета принята\n");
            } else {
                printf("Монета возвращена\n");
            }
        } else if (cmd == 'b') {
            if (balance == price) {
                balance = 0;
                printf("Товар выдан\n");
            } else {
                printf("Недостаточно средств\n");
            }
        } else if (cmd == 's') {
            printf("Баланс: %d руб.\n", balance);
        } else {
            printf("Неизвестная команда\n");
        }
        fflush(stdout);
    }

    return ferror(stdin) ? 1 : 0;
}
