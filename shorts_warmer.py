import time
import random
import logging
import os
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

# =====================================================================
# 🛡️ БЕЗОПАСНЫЕ НАСТРОЙКИ ПРОГРЕВА
# =====================================================================
LIKE_PROBABILITY = 0.35      # 35% видео получат лайк (примерно каждое третье)
# =====================================================================

class YouTubeShortsWarmer:
    def __init__(self, profile_path="./chrome_profile"):
        self.profile_path = os.path.abspath(profile_path)
        self.driver = None

    def setup_driver(self):
        logging.info("Инициализация браузера Chrome...")
        options = uc.ChromeOptions()
        options.add_argument(f"--user-data-dir={self.profile_path}")
        
        # Флаги стабильности и производительности для Windows
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--window-size=1280,1024")
        
        # Запуск драйвера
        self.driver = uc.Chrome(options=options, use_subprocess=True, version_main=149)
        self.driver.implicitly_wait(5)
        logging.info("Браузер успешно запущен.")

    def perform_random_mouse_movements(self):
        """Имитация случайных движений мыши для обхода анти-фрода."""
        try:
            window_size = self.driver.get_window_size()
            width = window_size.get('width', 1280)
            height = window_size.get('height', 1024)

            x_offset = random.randint(100, width - 200)
            y_offset = random.randint(100, height - 200)

            actions = ActionChains(self.driver)
            actions.move_by_offset(x_offset, y_offset).perform()
            actions.reset_actions()
        except Exception:
            pass

    def get_active_video_stats(self):
        """Поиск видео, находящегося в видимой зоне экрана."""
        js_script = """
        let videos = document.querySelectorAll('video');
        for (let v of videos) {
            if (v.readyState > 0 && !v.paused && v.duration > 0) {
                let rect = v.getBoundingClientRect();
                if (rect.top >= -200 && rect.top <= window.innerHeight && rect.height > 100) {
                    return { 'currentTime': v.currentTime, 'duration': v.duration };
                }
            }
        }
        return null;
        """
        try:
            return self.driver.execute_script(js_script)
        except Exception:
            return None

    def like_current_video(self):
        """Сканирует экран, находит ВИДИМУЮ кнопку лайка и кликает её."""
        logging.info("Пытаемся поставить лайк...")
        js_like = """
        let candidates = document.querySelectorAll('#like-button, [aria-label*="Like"], [aria-label*="Лайк"], [aria-label*="Нравится"]');
        let target = null;
        
        for (let el of candidates) {
            let rect = el.getBoundingClientRect();
            if (rect.top >= 0 && rect.top <= window.innerHeight && rect.width > 0) {
                target = el;
                break;
            }
        }
        
        if (target) {
            let btn = target.querySelector('button') || target.querySelector('[role="button"]') || target;
            let isLiked = target.classList.contains('style-default-active') || 
                          btn.getAttribute('aria-pressed') === 'true' || 
                          target.getAttribute('aria-pressed') === 'true';
            
            if (!isLiked) {
                btn.click();
                return 'liked';
            } else {
                return 'already_liked';
            }
        }
        return 'not_found';
        """
        try:
            result = self.driver.execute_script(js_like)
            if result == 'liked':
                logging.info("👍 Лайк успешно поставлен!")
            elif result == 'already_liked':
                logging.info("👍 Видео УЖЕ было лайкнуто ранее.")
            else:
                logging.warning("⚠️ Кнопка лайка не найдена на видимой части экрана.")
        except Exception as e:
            logging.error(f"Ошибка при попытке поставить лайк: {e}")

    def scroll_to_next_shorts(self):
        """Имитация свайпа (Arrow Down)."""
        logging.info("Переход к следующему видео (Arrow Down)...")
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            body.send_keys(Keys.ARROW_DOWN)
        except Exception as e:
            logging.error(f"Не удалось переключить видео: {e}")

    def choose_watch_strategy(self):
        """Выбор стратегии: 70% до конца, 20% скип на середине, 10% смотрим дважды."""
        rand = random.random()
        if rand < 0.70:
            return "full"
        elif rand < 0.90:
            return "half"
        else:
            return "double"

    def watch_shorts_loop(self, max_swipes=50):
        logging.info("Открытие YouTube Shorts...")
        self.driver.get("https://www.youtube.com/shorts")
        time.sleep(10) # Ожидание полной загрузки страницы

        for i in range(1, max_swipes + 1):
            logging.info(f"\n--- Старт просмотра Shorts #{i} из {max_swipes} ---")
            strategy = self.choose_watch_strategy()
            logging.info(f"Выбранная стратегия удержания: {strategy}")

            video_stats = None
            wait_attempts = 0
            while not video_stats and wait_attempts < 15:
                video_stats = self.get_active_video_stats()
                if not video_stats:
                    time.sleep(1)
                    wait_attempts += 1
            
            if not video_stats:
                logging.warning("Не удалось определить активное видео. Пробуем скроллить дальше.")
                self.scroll_to_next_shorts()
                time.sleep(2)
                continue

            duration = video_stats.get('duration', 15.0)
            logging.info(f"Определена длительность видео: {duration:.1f} сек.")

            loop_count = 0
            target_loops = 1 if strategy == "double" else 0
            last_current_time = 0
            
            has_liked = False
            start_loop_time = time.time()

            while True:
                stats = self.get_active_video_stats()
                if not stats:
                    time.sleep(0.5)
                    continue
                
                current_time = stats.get('currentTime', 0)
                duration = stats.get('duration', duration)

                if random.random() < 0.10:
                    self.perform_random_mouse_movements()

                if current_time < last_current_time - 1.0:
                    loop_count += 1
                    logging.info(f"Видео пошло на новый круг (просмотров: {loop_count + 1}).")
                
                last_current_time = current_time

                # --- ЛОГИКА ЛАЙКОВ (через 3 секунды после старта видео) ---
                elapsed_real_time = time.time() - start_loop_time
                if elapsed_real_time >= 3.0 and not has_liked:
                    has_liked = True
                    if random.random() < LIKE_PROBABILITY:
                        self.like_current_video()
                    else:
                        logging.info("Пропуск лайка (имитация поведения человека).")

                # --- ПРОВЕРКА ОКОНЧАНИЯ ВИДЕО ---
                if strategy == "half":
                    if current_time >= (duration / 2.0) and elapsed_real_time > 5.0:
                        logging.info(f"Скипаем на середине ({current_time:.1f}s / {duration:.1f}s).")
                        break
                elif strategy == "full":
                    if current_time >= (duration - 0.5) or loop_count > 0:
                        logging.info(f"Видео досмотрено до конца ({current_time:.1f}s / {duration:.1f}s).")
                        break
                elif strategy == "double":
                    if loop_count >= target_loops and current_time >= (duration - 0.5):
                        logging.info(f"Видео просмотрено дважды ({current_time:.1f}s / {duration:.1f}s).")
                        break
                    elif loop_count > target_loops: 
                        break

                time.sleep(0.5)

            pause_time = random.uniform(1.5, 4.0)
            logging.info(f"Пауза перед скроллом: {pause_time:.1f} сек...")
            time.sleep(pause_time)

            self.scroll_to_next_shorts()
            time.sleep(1)

        logging.info("Прогрев завершен. Закрытие сессии.")
        self.driver.quit()

if __name__ == "__main__":
    warmer = YouTubeShortsWarmer(profile_path="./youtube_warmer_profile")
    try:
        warmer.setup_driver()
        warmer.watch_shorts_loop(max_swipes=50)
    except KeyboardInterrupt:
        logging.info("Процесс прерван пользователем.")
        if warmer.driver:
            warmer.driver.quit()
    except Exception as e:
        logging.error(f"Произошла непредвиденная ошибка: {e}")
        if warmer.driver:
            warmer.driver.quit()