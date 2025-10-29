# 🔑 GitHub Authentication Fix

## ❌ The Problem

GitHub no longer accepts password authentication. You need a **Personal Access Token (PAT)**.

## ✅ Solution: Create Personal Access Token

### Step 1: Create Personal Access Token

1. **Go to GitHub**: https://github.com/settings/tokens
2. **Click**: "Generate new token" → "Generate new token (classic)"
3. **Note**: "NexGen Dashboard Deploy"
4. **Select scopes**:
   - ✅ `repo` (Full control of private repositories)
   - ✅ `workflow` (Update GitHub Action workflows)
5. **Click**: "Generate token"
6. **COPY THE TOKEN** (you won't see it again!)

### Step 2: Push with Token

```bash
# Method 1: Use token in URL (replace YOUR_TOKEN)
git remote set-url origin https://YOUR_TOKEN@github.com/5-harshit-shrivastava/project.git
git push -u origin main
```

OR

```bash
# Method 2: Use token as password
git push -u origin main
# Username: 5-harshit-shrivastava
# Password: YOUR_TOKEN (paste your token here)
```

### Step 3: Alternative - GitHub CLI (Easiest)

```bash
# Install GitHub CLI
winget install --id GitHub.cli

# Authenticate
gh auth login

# Push using CLI
gh repo create project --public --source=. --remote=origin --push
```

## 🚀 Quick Commands (Copy & Paste)

```bash
# After creating your Personal Access Token
cd "c:\Users\hp\OneDrive\Documents\Desktop\sakshi"
git remote set-url origin https://YOUR_TOKEN@github.com/5-harshit-shrivastava/project.git
git push -u origin main
```

## 🎯 What Happens Next

Once pushed successfully:

1. **GitHub Repository**: https://github.com/5-harshit-shrivastava/project
2. **Deploy to Streamlit Cloud**: https://share.streamlit.io
3. **Live Dashboard**: https://your-app-name.streamlit.app

## 📝 Important Notes

- **Keep your token secure** - treat it like a password
- **Token expires** - set a long expiration date
- **Repository will be public** - perfect for Streamlit Cloud deployment

## 🔧 Alternative: GitHub Desktop (No Terminal)

1. **Download**: https://desktop.github.com/
2. **Sign in** with your GitHub account
3. **Add repository**: Choose existing folder
4. **Publish** to GitHub
5. **Done!** No command line needed

---

**Your dashboard is ready to deploy once you push to GitHub! 🚀**
