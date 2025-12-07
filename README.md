

---

This sequence of commands and actions outlines the process for running a Streamlit web application named **ebook_store_streamlit.py** located within a folder called **ebook_store**, and organizing all project files inside a dedicated **pages** folder.

Here is a detailed explanation in English:

---

## 📂 Process Description

The instructions are a set of sequential steps used to launch a web application developed with the Streamlit Python library. Streamlit is an open-source framework for quickly turning Python scripts into interactive web applications for data science and machine learning.
In this setup, all application code files are stored inside a folder named **pages**, which Streamlit automatically recognizes as additional application pages.

---

## 💻 Step-by-Step Explanation

---

### **open โฟล์เดอร์ ebook_store (Open the ebook_store folder)**

**Action:**
This first step instructs the user to navigate to and open a specific directory (folder) named **ebook_store**.

**Purpose:**
The ebook_store folder is the root directory of the project. Before running the application, you must **create a folder named `pages`** inside it.
This folder contains **all Python code files** used by the application, including additional pages for multi-page navigation.

Example structure:

```
ebook_store/
│── ebook_store_streamlit.py
│── pages/
│     │── all your .py code files here
```

---

### **Open terminal (Open terminal)**

**Action:**
This instructs the user to open a command-line interface (CLI) application, commonly referred to as the Terminal (or Command Prompt/PowerShell on Windows).

**Context:**
After opening the folder in the previous step, the user must ensure the terminal is opened or navigated to the **ebook_store** directory. This is crucial because command-line tools execute commands relative to the current working directory.

Example:

```
cd path/to/ebook_store
```

---

### ⚠️ **Important: Don’t forget to update your SQLite3 database path**

Since your **entire code is inside the pages folder**, make sure that any database path inside those Python files correctly points to your SQLite database.

For example:

```python
DB_PATH = "../data/ebooks.db"
```

You must adjust the path depending on where your database file is stored.

---

### **Input command || streamlit run ebook_store_streamlit.py || (Type streamlit run ebook_store_streamlit.py)**

**Action:**
This is the command that is executed in the terminal:

```
streamlit run ebook_store_streamlit.py
```

**Explanation:**

* **streamlit**: This is the main command for interacting with the Streamlit library, indicating that the user wants to run a Streamlit operation.
* **run**: This is the subcommand that tells the Streamlit application to execute a Python script and host it as a web application.
* **ebook_store_streamlit.py**: This is the target Python file that contains the application's main launching script.

---

### **Outcome:**

When this command is executed, Streamlit does the following:

* It reads the Python code in the file.
* It loads all additional pages located inside the **pages** folder.
* It starts a local web server (usually on a port like 8501).
* It automatically opens the web application in the user's default web browser.

---

### **Purpose:**

The final result is the Streamlit web application, which presumably displays an interface for an ebook store, becoming accessible for interaction. The additional code files stored inside the **pages** folder provide multiple views or features within the application.

---


