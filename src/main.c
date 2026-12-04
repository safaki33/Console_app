
#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/sys/printk.h>
#include <stdint.h>
#include <zephyr/debug/thread_analyzer.h> 

/* =========================================================
 * 1. SABITLER (CONFIGURATION)
 * ========================================================= */

/* Devicetree'deki led0 takma adını kullanıyoruz. */
#define LED0_NODE DT_ALIAS(led0)

/* LED her 500 ms'de bir durum değiştirecek. */
#define BLINK_INTERVAL_MS 500

/* Konsol her 1000 ms'de bir mesaj yazdıracak. */
#define CONSOLE_INTERVAL_MS 1000

/* Thread stack boyutları (byte). */
#define LED_THREAD_STACK_SIZE     1024
#define CONSOLE_THREAD_STACK_SIZE 2048

/* Zephyr'de küçük pozitif sayı daha yüksek önceliklidir. */
#define LED_THREAD_PRIORITY      7
#define CONSOLE_THREAD_PRIORITY  7


/* =========================================================
 * 2. DONANIM TANIMI
 * ========================================================= */

/* LED pin bilgilerini Devicetree üzerinden alıyoruz. */
static const struct gpio_dt_spec led =
    GPIO_DT_SPEC_GET(LED0_NODE, gpios);


/* =========================================================
 * 3. THREAD STACK VE TCB TANIMLARI
 * ========================================================= */

/* LED thread'inin kendine ait stack alanı. */
K_THREAD_STACK_DEFINE(led_thread_stack,
                      LED_THREAD_STACK_SIZE);

/* LED thread'inin Thread Control Block (TCB) yapısı. */
static struct k_thread led_thread_data;


/* Konsol thread'inin kendine ait stack alanı. */
K_THREAD_STACK_DEFINE(console_thread_stack,
                      CONSOLE_THREAD_STACK_SIZE);

/* Konsol thread'inin TCB yapısı. */
static struct k_thread console_thread_data;


/* =========================================================
 * 4. LED THREAD - ENTRY FUNCTION
 * ========================================================= */

/*
 * Bu fonksiyon LED'in durumunu her 500 ms'de değiştirir.
 *
 * arg1, arg2 ve arg3 Zephyr'in standart thread
 * giriş fonksiyonu parametreleridir.
 *
 * Bu uygulamada argüman kullanmıyoruz.
 */
static void led_thread(void *arg1, void *arg2, void *arg3)
{
    int ret;

    while (1) {

        /* LED'in mevcut durumunu tersine çevir. */
        ret = gpio_pin_toggle_dt(&led);

        if (ret < 0) {
            printk("HATA: LED durumu degistirilemedi: %d\n",
                   ret);
            return;
        }

        /*
         * LED thread'ini belirtilen sure boyunca uyut.
         *
         * Bu sırada CPU başka hazır thread'leri
         * çalıştırabilir.
         */
        k_msleep(BLINK_INTERVAL_MS);
    }
}


/* =========================================================
 * 5. CONSOLE THREAD - ENTRY FUNCTION
 * ========================================================= */

/*
 * Bu fonksiyon her 1000 ms'de:
 *
 * 1. Çalışan thread'in adını alır.
 * 2. Sistem açılışından beri geçen süreyi okur.
 * 3. Bilgileri konsola yazdırır.
 */
static void console_thread(void *arg1, void *arg2, void *arg3)
{
    while (1) {

        k_tid_t current_thread = k_current_get();

        const char *thread_name =
            k_thread_name_get(current_thread);

        int64_t uptime_ms = k_uptime_get();

        printk("\nThread: %s | Uptime: %lld ms\n",
               thread_name,
               (long long)uptime_ms);

        /* Thread stack ve CPU istatistikleri */
        thread_analyzer_print(0);

        k_msleep(CONSOLE_INTERVAL_MS);
    }
}

/* =========================================================
 * 6. MAIN FUNCTION
 * ========================================================= */

int main(void)
{
    int ret;

    printk("Zephyr iki thread uygulamasi basliyor...\n");

    /* -----------------------------------------------------
     * DONANIM HAZIRLIGI
     * ----------------------------------------------------- */

    /* GPIO kontrolcüsü kullanıma hazır mı? */
    if (!gpio_is_ready_dt(&led)) {
        printk("HATA: LED GPIO kontrolcusu hazir degil!\n");
        return 0;
    }

    /* LED pinini başlangıçta pasif çıkış olarak ayarla. */
    ret = gpio_pin_configure_dt(&led,
                                GPIO_OUTPUT_INACTIVE);

    if (ret < 0) {
        printk("HATA: LED GPIO yapilandirilamadi: %d\n",
               ret);
        return 0;
    }


    /* -----------------------------------------------------
     * LED THREAD OLUSTURMA
     * ----------------------------------------------------- */

    /*
     * Parametreler:
     *
     * 1. TCB adresi
     * 2. Stack adresi
     * 3. Stack boyutu
     * 4. Entry function
     * 5-7. Fonksiyon argümanları
     * 8. Thread önceliği
     * 9. Thread seçenekleri
     * 10. Başlangıç gecikmesi
     */

    k_tid_t led_tid = k_thread_create(
        &led_thread_data,
        led_thread_stack,
        K_THREAD_STACK_SIZEOF(led_thread_stack),
        led_thread,
        NULL, NULL, NULL,
        LED_THREAD_PRIORITY,
        0,
        K_FOREVER
    );

    /* Thread'e okunabilir isim ver. */
    ret = k_thread_name_set(led_tid, "led_blinky");

    if (ret < 0) {
        printk("HATA: LED thread adi atanamadi: %d\n", ret);
        return 0;
    }


    /* -----------------------------------------------------
     * CONSOLE THREAD OLUSTURMA
     * ----------------------------------------------------- */

    k_tid_t console_tid = k_thread_create(
        &console_thread_data,
        console_thread_stack,
        K_THREAD_STACK_SIZEOF(console_thread_stack),
        console_thread,
        NULL, NULL, NULL,
        CONSOLE_THREAD_PRIORITY,
        0,
        K_FOREVER
    );

    /* Konsol thread'ine isim ver. */
    ret = k_thread_name_set(console_tid, "console_thread");

    if (ret < 0) {
        printk("HATA: Console thread adi atanamadi: %d\n",
               ret);
        return 0;
    }


    /* -----------------------------------------------------
     * THREAD'LERI BASLAT
     * ----------------------------------------------------- */

    /*
     * Thread'leri K_FOREVER ile oluşturduk.
     *
     * Böylece thread'ler isimlendirme bitmeden çalışmaz.
     *
     * k_thread_start() ile çalışmaya hazır hale getiriyoruz.
     */

    k_thread_start(led_tid);
    k_thread_start(console_tid);

    printk("Iki thread baslatildi.\n");

    return 0;
}
