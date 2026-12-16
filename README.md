
# ✦ Nova AI — Personal AI Chatbot

Nova AI is a personal AI chatbot built using Python, FastAPI, Google Gemini API, HTML, CSS, JavaScript, and SQLite.

It provides an interactive chat experience with a modern dark interface and AI-powered responses.

## ✨ Features

- AI-powered conversations using Google Gemini
- Modern black-and-green chat interface
- Conversation history stored using SQLite
- PDF, DOCX, and TXT document uploads
- Document text extraction and analysis
- Browser-based voice input and speech output
- Customizable AI personality

## 🛠️ Technologies Used

- Python
- FastAPI
- Google Gemini API
- HTML5
- CSS3
- JavaScript
- SQLite

## 📁 Project Structure

```text
Python_ChatBot/
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── script.js
```

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Python_ChatBot
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
venv\Scripts\activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file using `.env.example` as a template.

Add your own Google Gemini API key and an available Gemini model name.

### 6. Run Nova

```bash
python -m uvicorn main:app --reload
```

Open your browser at:

http://127.0.0.1:8000

## 🔐 Security

- API keys are stored in environment variables.
- Never publish your `.env` file.
- Keep personal databases and private documents out of the repository.

## 🔮 Future Improvements

- Multiple-file uploads
- Image understanding
- Improved long-term memory
- Enhanced document processing
- Deployment with secure authentication

## 👨‍💻 Author

Created as a personal AI development project.


## 📸 Application Preview

![Nova AI Chatbot](screenshots/nova-home.png)
