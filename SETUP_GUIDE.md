# Setup Guide - Security Phase 1 Complete

## ✅ What's Fixed

### Critical Security Issues Resolved:
1. **Password Hashing** - All passwords now use bcrypt (4-rounds)
2. **CORS Restriction** - CORS limited to trusted origins only
3. **Secret Key** - Mandatory environment variable (no defaults)
4. **Hardcoded Credentials** - Removed all default accounts
5. **Input Validation** - Strong validation on auth endpoints
6. **Comprehensive Logging** - All security events logged

---

## 🚀 Quick Start

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Generate Secure Key
```bash
# On Linux/macOS:
python -c "import secrets; print(secrets.token_hex(32))"

# Example output:
# a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2
```

### Step 3: Set Environment Variables
**Linux/macOS (.bash_profile or .bashrc):**
```bash
export SECRET_KEY="your-generated-key-here"
export CORS_ORIGINS="http://localhost:5000,http://localhost:3000"
```

**Windows PowerShell:**
```powershell
$env:SECRET_KEY = "your-generated-key-here"
$env:CORS_ORIGINS = "http://localhost:5000,http://localhost:3000"
```

**Or create `.env` file** (copy from `.env.example`):
```
SECRET_KEY=your-generated-key-here
CORS_ORIGINS=http://localhost:5000,http://localhost:3000
FLASK_ENV=development
```

Then load it:
```bash
python -c "from dotenv import load_dotenv; load_dotenv()"
```

### Step 4: Run Application
```bash
python app.py
```

You should see:
```
 * Running on http://localhost:5000
[INFO] Database initialized successfully
[INFO] Application initialized successfully
```

### Step 5: Create First User
1. Navigate to `http://localhost:5000/signup`
2. Create account with:
   - Username: 3-50 alphanumeric characters
   - Password: minimum 8 characters
3. Login with created account

---

## 🧪 Testing Checklist

### Authentication Tests
- [ ] Cannot login without username and password
- [ ] Cannot login with wrong password (no user enumeration)
- [ ] Cannot login with wrong username
- [ ] Successful login redirects to index
- [ ] Login logs failed attempts with IP
- [ ] Cannot signup with empty fields
- [ ] Cannot signup with username < 3 chars
- [ ] Cannot signup with username > 50 chars
- [ ] Cannot signup with non-alphanumeric username
- [ ] Cannot signup with password < 8 chars
- [ ] Cannot signup with password > 128 chars
- [ ] Cannot signup with duplicate username
- [ ] Successful signup creates hashed password in DB
- [ ] Signup logs new user creation

### Security Tests
- [ ] App fails if SECRET_KEY not set (expected!)
- [ ] CORS requests only allowed from configured origins
- [ ] Session expires on logout
- [ ] Password stored as bcrypt hash (not plaintext)
- [ ] Database logs all operations

### Database Verification
```bash
# Check password is hashed (Linux/macOS):
sqlite3 monitorai.db "SELECT username, substr(password, 1, 20) FROM users LIMIT 1;"

# Output should show hashed password like: $2b$12$...
# NOT plaintext like: admin123
```

---

## 📋 Logging Configuration

Logs are stored in `logs/app.log` with entries like:
```
2026-06-22 10:30:15,123 - app - INFO - Successful login for user: testuser
2026-06-22 10:30:20,456 - app - WARNING - Failed login attempt for user: admin from 127.0.0.1
2026-06-22 10:30:25,789 - database - INFO - User created: newuser with role viewer
```

Monitor security events:
```bash
# Watch real-time logs (Linux/macOS):
tail -f logs/app.log | grep -i "warning\|error\|critical"
```

---

## 🔐 Production Deployment Checklist

Before deploying to production:
- [ ] Set strong unique SECRET_KEY (32+ characters)
- [ ] Configure CORS_ORIGINS with your domain only
- [ ] Set FLASK_ENV=production
- [ ] Enable HTTPS/SSL (next phase)
- [ ] Set up centralized logging (e.g., ELK Stack)
- [ ] Configure database backups
- [ ] Review logs regularly for security events
- [ ] Implement rate limiting (Phase 2)
- [ ] Add API key authentication for services
- [ ] Regular security audits

---

## 🚨 Troubleshooting

### "SECRET_KEY environment variable not set"
- Solution: Set SECRET_KEY before running (see Step 2-3 above)

### "ModuleNotFoundError: No module named 'bcrypt'"
- Solution: Run `pip install bcrypt==4.1.2`

### "logs directory not found"
- Solution: App creates it automatically; if permission denied, manually create:
  ```bash
  mkdir -p logs
  chmod 755 logs
  ```

### Login always fails
- Solution: Make sure password is 8+ characters; check logs for details

### CORS errors in browser console
- Solution: Add your domain to CORS_ORIGINS environment variable

---

## 📚 Next Phase (Phase 2 - Architecture)
- Refactor monolithic app.py into modules
- Implement connection pooling
- Add thread-safe operations
- Create config.py
- Add comprehensive error handling

See: [SECURITY_FIXES.md](SECURITY_FIXES.md) for more details.
