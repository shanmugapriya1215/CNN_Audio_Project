# ✅ Security Implementation Verification Checklist

Use this checklist to verify all security improvements are working correctly.

---

## 🔍 Pre-Deployment Checks

### Code Quality
- [ ] Run `python -m py_compile app.py` - no syntax errors
- [ ] Run `python -m py_compile database.py` - no syntax errors  
- [ ] Check imports: `python -c "import bcrypt; print('bcrypt OK')"`
- [ ] Check torch: `python -c "import torch; print('torch OK')"`

### Requirements
- [ ] `bcrypt==4.1.2` added to requirements.txt
- [ ] All other requirements unchanged
- [ ] `pip list | grep bcrypt` shows bcrypt installed

### Environment Setup
- [ ] Generated SECRET_KEY: `python -c "import secrets; print(secrets.token_hex(32))"`
- [ ] SECRET_KEY set in environment/`.env`
- [ ] CORS_ORIGINS configured (or using default)
- [ ] Verified `export SECRET_KEY="..."` works

---

## 🚀 Startup Verification

### Application Starts
```bash
export SECRET_KEY="your-key-here"
python app.py
```

✅ Expected output:
```
 * Running on http://localhost:5000
[INFO] Database initialized successfully
[INFO] Application initialized successfully
```

❌ If you see:
- `SECRET_KEY environment variable not set` → Set SECRET_KEY first
- `ModuleNotFoundError: bcrypt` → Run `pip install bcrypt`
- Other errors → Check logs/app.log

---

## 🔐 Security Feature Tests

### Test 1: Password Hashing
```bash
# After creating a user via signup, check it's hashed:
sqlite3 monitorai.db "SELECT username, substr(password, 1, 30) FROM users LIMIT 1;"
```

✅ Password should start with: `$2b$12$...` (bcrypt format)
❌ If it's plaintext: Migration needed (see MIGRATION_GUIDE.md)

### Test 2: Login Success
1. Create account: username=`testuser`, password=`Password123`
2. Logout
3. Login with: `testuser` / `Password123`
4. ✅ Should redirect to index page
5. Check logs: `tail logs/app.log | grep "Successful login"`

### Test 3: Login Failure - Wrong Password
1. Go to /login
2. Enter: username=`testuser`, password=`WrongPassword`
3. ✅ Should show "Invalid credentials"
4. Check logs: `tail logs/app.log | grep "Failed login"`

### Test 4: Login Failure - Empty Credentials
1. Go to /login
2. Leave username and password empty
3. Click login
4. ✅ Should show "Username and password required"

### Test 5: Signup Validation - Weak Password
1. Go to /signup
2. Create: username=`newuser`, password=`short`
3. ✅ Should show "Password must be 8-128 characters"

### Test 6: Signup Validation - Invalid Username
1. Go to /signup
2. Create: username=`user@123`, password=`ValidPass123`
3. ✅ Should show "Username must be alphanumeric"

### Test 7: CORS Configuration
Check that CORS is restricted:
```bash
# In app.py, should see:
grep "cors_allowed_origins" app.py
# Should show: read from environment, not '*'
```

### Test 8: Secret Key Required
```bash
# Unset SECRET_KEY and run:
unset SECRET_KEY  # or remove from environment
python app.py
```
✅ Should see: `CRITICAL: SECRET_KEY environment variable not set`

---

## 📝 Logging Verification

### Check Log File Exists
```bash
ls -la logs/app.log
```
✅ Should show file with recent timestamp

### Verify Log Entries
```bash
tail -20 logs/app.log
```
✅ Should see entries like:
- `Application initialized successfully`
- `Database initialized successfully`
- `Successful login for user: ...`
- `Failed login attempt for user: ...`

### Monitor Live Logs
```bash
# Linux/macOS:
tail -f logs/app.log

# Windows PowerShell:
Get-Content logs/app.log -Wait
```

---

## 🔄 Database Migration Test (If Existing DB)

### Step 1: Backup
```bash
cp monitorai.db monitorai.db.backup
```

### Step 2: Run Migration
```bash
python migrate_passwords.py
```
✅ Should show:
```
Found X users to migrate...
  ✓ username1 - migrated successfully
  ✓ username2 - migrated successfully
...
Migration complete: X users migrated, 0 failed
```

### Step 3: Verify Hashing
```bash
sqlite3 monitorai.db "SELECT username, substr(password, 1, 30) FROM users;"
```
✅ All passwords should start with `$2b$12$`

### Step 4: Test Logins
- Try login with old password
- ✅ Should work (bcrypt recognizes the hash)

---

## 🛡️ Security Best Practices

After verification, implement these:

### Development
- [ ] `.env` file created (not committed)
- [ ] `.gitignore` configured
- [ ] Logs directory not committed
- [ ] Database not committed

### Documentation
- [ ] Team read SETUP_GUIDE.md
- [ ] Team understands bcrypt vs plaintext
- [ ] Emergency procedures documented
- [ ] Backup procedures in place

### Monitoring
- [ ] Set up log rotation
- [ ] Alert on failed login attempts (10+)
- [ ] Regular log review (daily)
- [ ] Track password change events

---

## 🚨 Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| SECRET_KEY error | Not set | `export SECRET_KEY="..."` |
| bcrypt import error | Not installed | `pip install bcrypt==4.1.2` |
| No logs directory | Permission issue | `mkdir -p logs && chmod 755 logs` |
| Login fails but password correct | Not migrated | Run `MIGRATION_GUIDE.md` |
| CORS errors in browser | Origins mismatch | Check CORS_ORIGINS config |
| Logs not updating | File locked | Check permissions on logs/app.log |

---

## ✨ Final Checklist

**Before declaring "ready for production":**

Security:
- [ ] All tests passing
- [ ] No plaintext passwords in DB
- [ ] Logging working for all events
- [ ] CORS properly restricted
- [ ] SECRET_KEY required (no defaults)

Functionality:
- [ ] Signup creates valid users
- [ ] Login works with correct credentials
- [ ] Login fails with wrong credentials
- [ ] Existing predictions still load
- [ ] File uploads work

Documentation:
- [ ] SETUP_GUIDE.md reviewed
- [ ] SECURITY_FIXES.md understood
- [ ] PHASE1_SUMMARY.md shared with team
- [ ] Team trained on new procedures

---

**✅ All checks passing?** → Ready for Phase 2!

For issues, see [SETUP_GUIDE.md](SETUP_GUIDE.md) or [SECURITY_FIXES.md](SECURITY_FIXES.md)
