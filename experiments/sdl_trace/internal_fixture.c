/* Owned two-thread calibration: same-value zero store, then one store. */
#include <pthread.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t condition = PTHREAD_COND_INITIALIZER;
static int done;
static volatile unsigned char success;

__attribute__((noinline)) void fixture_result(volatile unsigned char *p, int result)
{
    __asm__ volatile("" : : "r"(p), "r"(result) : "memory");
}

__attribute__((noinline)) void fixture_recreate(void)
{
    puts("recreate");
}

__attribute__((noinline)) static void store(volatile unsigned char *p, unsigned char value)
{
    __asm__ volatile("movb %b1,(%0)\n.globl fixture_store_after\nfixture_store_after:"
                     : : "r"(p), "q"(value) : "memory");
}

static void *worker(void *argument)
{
    unsigned char value = (unsigned char)(uintptr_t)argument;
    fixture_result(&success, value ? 0 : -1000001004);
    store(&success, value);
    pthread_mutex_lock(&lock);
    done = 1;
    pthread_cond_signal(&condition);
    pthread_mutex_unlock(&lock);
    return NULL;
}

int main(void)
{
    for (uintptr_t value = 0; value < 2; value++) {
        done = 0;
        success = 0;
        pthread_t thread;
        if (pthread_create(&thread, NULL, worker, (void *)value)) return 2;
        pthread_mutex_lock(&lock);
        while (!done) pthread_cond_wait(&condition, &lock);
        pthread_mutex_unlock(&lock);
        unsigned actual;
        __asm__ volatile("movzbl (%1),%0\n.globl fixture_read_after\nfixture_read_after:"
                         : "=a"(actual) : "r"(&success) : "memory");
        if (!actual) fixture_recreate();
        if (actual != value || pthread_join(thread, NULL)) return 3;
        printf("result=%u\n", actual);
    }
    if (getenv("LDF_FIXTURE_WAIT")) sleep(2);
    return 0;
}
