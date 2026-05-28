import tkinter as tk
from tkinter import filedialog, messagebox
import os
import json
import logging
from datetime import datetime

from similarity import read_text_file, calculate_similarity, similarity_to_percentage

logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

def load_config(config_path: str = "config.json") -> dict:
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        logger.info("Конфігурацію завантажено успішно.")
        return config
    except FileNotFoundError:
        logger.warning("config.json не знайдено. Використовуються значення за замовчуванням.")
        return {
            "version": "1.0.0",
            "language": "uk",
            "theme_color": "#f0f0f0",
            "default_output_dir": "./reports",
            "supported_formats": [".txt"]
        }
    except json.JSONDecodeError as e:
        logger.error(f"Помилка читання config.json: {e}")
        messagebox.showerror("Помилка конфігурації", f"Некоректний формат config.json:\n{e}")
        return {}

class PlagiarismApp:
    def __init__(self, root: tk.Tk, config: dict):
        self.root = root
        self.config = config
        self.file1_path = tk.StringVar()
        self.file2_path = tk.StringVar()
        self.result_text = tk.StringVar()

        self.output_dir = config.get("default_output_dir", "./reports")
        os.makedirs(self.output_dir, exist_ok=True)

        self._setup_ui()
        logger.info("Графічний інтерфейс ініціалізовано.")

    def _setup_ui(self):
        version = self.config.get("version", "1.0.0")
        self.root.title(f"AI Plagiarism Checker v{version}")

        self.root.geometry("700x450")
        self.root.resizable(True, True)

        bg_color = self.config.get("theme_color", "#f0f0f0")
        self.root.configure(bg=bg_color)

        frame_files = tk.Frame(self.root, bg=bg_color)
        frame_files.pack(pady=20, padx=20, fill="x")

        tk.Label(frame_files, text="Документ 1:", bg=bg_color, font=("Arial", 10, "bold")).grid(row=0, column=0, sticky="w", pady=5)
        tk.Entry(frame_files, textvariable=self.file1_path, width=50, state="readonly").grid(row=0, column=1, padx=5)
        tk.Button(frame_files, text="Обрати...", command=self._choose_file1, width=10).grid(row=0, column=2)

        tk.Label(frame_files, text="Документ 2:", bg=bg_color, font=("Arial", 10, "bold")).grid(row=1, column=0, sticky="w", pady=5)
        tk.Entry(frame_files, textvariable=self.file2_path, width=50, state="readonly").grid(row=1, column=1, padx=5)
        tk.Button(frame_files, text="Обрати...", command=self._choose_file2, width=10).grid(row=1, column=2)

        frame_action = tk.Frame(self.root, bg=bg_color)
        frame_action.pack(pady=10)

        tk.Button(frame_action, text="Порівняти", command=self._compare_files,
                  bg="#4CAF50", fg="white", font=("Arial", 12, "bold"),
                  width=20, height=2).pack()

        frame_result = tk.Frame(self.root, bg="white", relief="ridge", bd=2)
        frame_result.pack(pady=15, padx=20, fill="x")

        tk.Label(frame_result, text="Результат схожості:", bg="white", font=("Arial", 10)).pack(pady=5)
        self.result_label = tk.Label(frame_result, textvariable=self.result_text,
                                     bg="white", font=("Arial", 16, "bold"), fg="#333")
        self.result_label.pack(pady=5)

        frame_save = tk.Frame(self.root, bg=bg_color)
        frame_save.pack(pady=10)

        tk.Button(frame_save, text="Зберегти звіт", command=self._save_report,
                  bg="#2196F3", fg="white", font=("Arial", 10),
                  width=15).pack()

        tk.Button(frame_save, text="Зберегти як JSON", command=self._save_report_json,
        bg="#FF9800", fg="white", font=("Arial", 10),
        width=15).pack(pady=5)

        menubar = tk.Menu(self.root)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Про програму", command=self._show_about)
        menubar.add_cascade(label="Визначення текстової подібності", menu=help_menu)
        self.root.config(menu=menubar)

    def _choose_file1(self):
        filepath = filedialog.askopenfilename(
            title="Оберіть перший документ",
            filetypes=[("Текстові файли", "*.txt"), ("Всі файли", "*.*")]
        )
        if filepath:
            self.file1_path.set(filepath)
            logger.info(f"Обрано файл 1: {filepath}")

    def _choose_file2(self):
        filepath = filedialog.askopenfilename(
            title="Оберіть другий документ",
            filetypes=[("Текстові файли", "*.txt"), ("Всі файли", "*.*")]
        )
        if filepath:
            self.file2_path.set(filepath)
            logger.info(f"Обрано файл 2: {filepath}")

    def _validate_file_extension(self, filepath: str) -> bool:
        ext = os.path.splitext(filepath)[1].lower()
        supported = self.config.get("supported_formats", [".txt"])
        return ext in supported

    def _compare_files(self):
        path1 = self.file1_path.get()
        path2 = self.file2_path.get()

        if not path1 or not path2:
            messagebox.showwarning("Увага", "Будь ласка, оберіть обидва файли.")
            logger.warning("Спроба порівняння без вибору файлів.")
            return

        if not os.path.exists(path1):
            messagebox.showerror("Помилка", f"Файл не знайдено:\n{path1}")
            logger.error(f"Файл 1 не існує: {path1}")
            return

        if not os.path.exists(path2):
            messagebox.showerror("Помилка", f"Файл не знайдено:\n{path2}")
            logger.error(f"Файл 2 не існує: {path2}")
            return

        if not self._validate_file_extension(path1):
            messagebox.showerror("Помилка", f"Непідтримуваний формат файлу 1.\nДозволені: {self.config.get('supported_formats')}")
            logger.warning(f"Непідтримуваний формат: {path1}")
            return

        if not self._validate_file_extension(path2):
            messagebox.showerror("Помилка", f"Непідтримуваний формат файлу 2.\nДозволені: {self.config.get('supported_formats')}")
            logger.warning(f"Непідтримуваний формат: {path2}")
            return

        try:
            text1 = read_text_file(path1)
            text2 = read_text_file(path2)
            similarity = calculate_similarity(text1, text2)
            percentage = similarity_to_percentage(similarity)

            self.result_text.set(percentage)
            self.last_result = {
                "file1": path1,
                "file2": path2,
                "similarity": similarity,
                "percentage": percentage,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            logger.info(f"Порівняння виконано: {path1} vs {path2} -> {percentage}")

        except ValueError as e:
            messagebox.showerror("Помилка даних", str(e))
            logger.error(f"Помилка даних: {e}")
        except Exception as e:
            messagebox.showerror("Критична помилка", f"Сталася неочікувана помилка:\n{e}")
            logger.exception("Критична помилка під час порівняння")

    def _save_report(self):
        if not hasattr(self, 'last_result'):
            messagebox.showwarning("Увага", "Спочатку виконайте порівняння.")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_filename = f"report_{timestamp}.txt"
        report_path = os.path.join(self.output_dir, report_filename)

        try:
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(f"Дата: {self.last_result['timestamp']}\n")
                f.write(f"Файл 1: {self.last_result['file1']}\n")
                f.write(f"Файл 2: {self.last_result['file2']}\n")
                f.write(f"Схожість: {self.last_result['percentage']}\n")
                f.write(f"Коефіцієнт: {self.last_result['similarity']:.4f}\n")

            messagebox.showinfo("Успіх", f"Звіт збережено:\n{report_path}")
            logger.info(f"Звіт збережено: {report_path}")

        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти звіт:\n{e}")
            logger.error(f"Помилка збереження звіту: {e}")

    def _save_report_json(self):
        if not hasattr(self, 'last_result'):
            messagebox.showwarning("Увага", "Спочатку виконайте порівняння.")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_filename = f"report_{timestamp}.json"
        report_path = os.path.join(self.output_dir, report_filename)

        try:
            report_data = {
                "program": f"AI Plagiarism Checker v{self.config.get('version', '1.0.0')}",
                "date": self.last_result['timestamp'],
                "file1": self.last_result['file1'],
                "file2": self.last_result['file2'],
                "similarity_percentage": self.last_result['percentage'],
                "similarity_coefficient": round(self.last_result['similarity'], 4)
            }
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, ensure_ascii=False, indent=4)

            messagebox.showinfo("Успіх", f"JSON-звіт збережено:\n{report_path}")
            logger.info(f"JSON-звіт збережено: {report_path}")

        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти JSON-звіт:\n{e}")
            logger.error(f"Помилка збереження JSON-звіту: {e}")

    def _show_about(self):
        version = self.config.get("version", "1.0.0")
        messagebox.showinfo(
            "Про програму",
            f"AI Plagiarism Checker v{version}\n\n"
            "Призначення: перевірка текстових документів на схожість.\n"
            "Технології: TF-IDF + косинусна подібність.\n\n"
        )

if __name__ == "__main__":
    config = load_config()
    root = tk.Tk()
    app = PlagiarismApp(root, config)
    root.mainloop()
