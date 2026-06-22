# Migration Guide - Plaintext to Bcrypt Password Migration

## For Users with Existing Databases

If you have an existing MonitorAI database with plaintext passwords, follow this guide to safely migrate to bcrypt hashing.

### Important ⚠️
- **BACKUP YOUR DATABASE FIRST**: `cp monitorai.db monitorai.db.backup`
- This is a ONE-WAY migration (cannot revert plaintext passwords)
- Test in development environment first

---

## Migration Steps

### Option 1: Manual Clean Migration (Recommended for New Deployments)
```bash
# Delete old database (if no important data)
rm monitorai.db

# Start fresh with new secure setup
export SECRET_KEY="your-generated-key"
python app.py

# Create users via signup form
```

### Option 2: Migrate Existing Users (Preserve Data)

#### Step 1: Backup Database
```bash
cp monitorai.db monitorai.db.backup
```

#### Step 2: Run Migration Script
Create file `migrate_passwords.py`:

```python
import sqlite3
from database import hash_password

# Connect to database
conn = sqlite3.connect('monitorai.db')
conn.row_factory = sqlite3.Row
c = conn.cursor()

# Get all users
users = c.execute('SELECT id, username, password FROM users').fetchall()

print(f"Found {len(users)} users to migrate...")

migrated = 0
failed = 0

for user in users:
    user_id, username, plaintext_password = user['id'], user['username'], user['password']
    
    # Skip if already hashed (starts with $2b$)
    if plaintext_password.startswith('$2b$'):
        print(f"  ✓ {username} - already migrated")
        continue
    
    try:
        # Hash the plaintext password
        hashed = hash_password(plaintext_password)
        
        # Update database
        c.execute('UPDATE users SET password = ? WHERE id = ?', 
                 (hashed, user_id))
        
        print(f"  ✓ {username} - migrated successfully")
        migrated += 1
    except Exception as e:
        print(f"  ✗ {username} - FAILED: {e}")
        failed += 1

# Commit changes
conn.commit()
conn.close()

print(f"\nMigration complete: {migrated} users migrated, {failed} failed")
```

Run migration:
```bash
python migrate_passwords.py
```

#### Step 3: Verify Migration
```bash
# Check all passwords are hashed
sqlite3 monitorai.db "SELECT username, substr(password, 1, 20) as hash_start FROM users;"

# All should start with: $2b$12$
```

Example output:
```
admin|$2b$12$ABC123DEF456...
operator|$2b$12$XYZ789GHI012...
viewer|$2b$12$PQR345STU678...
```

#### Step 4: Test Login
1. Start application with new code
2. Test login with known passwords
3. Should work normally

---

## Safety Checks

### Before Migration:
- [ ] Database backed up to safe location
- [ ] Test environment available
- [ ] Can roll back if issues occur

### During Migration:
- [ ] Script shows progress
- [ ] No errors reported
- [ ] All users processed

### After Migration:
- [ ] All passwords hashed (start with `$2b$`)
- [ ] Can login with existing passwords
- [ ] New signups still hash passwords correctly
- [ ] Logs show successful operations

---

## Rollback (If Something Goes Wrong)

```bash
# Restore from backup
cp monitorai.db monitorai.db.broken
cp monitorai.db.backup monitorai.db

# Use old code version
git checkout <old-commit-hash>

# Verify login works
python app.py
```

---

## FAQ

**Q: Will passwords work after migration?**
A: Yes! Bcrypt verification still works with original plaintext passwords.

**Q: What if migration fails halfway?**
A: Some users will have hashed passwords, some plaintext. You can re-run the script - it skips already-hashed passwords.

**Q: Can I test without affecting production?**
A: Yes! Copy database to test environment, migrate there, verify, then do production.

**Q: What about super old passwords?**
A: Migration script only hashes - it doesn't validate password strength. Existing weak passwords remain weak (but now hashed).

---

## Next Steps

After successful migration:
1. ✅ Passwords now protected with bcrypt
2. 📝 Monitor logs for security events
3. 🔐 Consider Phase 2 improvements (HTTPS, rate limiting)
4. 📊 Regular security audits

For questions or issues, see: [SETUP_GUIDE.md](SETUP_GUIDE.md)
