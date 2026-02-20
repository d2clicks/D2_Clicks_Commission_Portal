import sqlite3

# Connect to the database (it will create if it doesn't exist)
conn = sqlite3.connect('data/commissions.db')
c = conn.cursor()

# Create members table
c.execute('''
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE,
    email TEXT,
    monthly_commission REAL DEFAULT 0
)
''')

# Create events table
c.execute('''
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    name TEXT,
    date TEXT,
    total_profit REAL,
    attendees TEXT
)
''')

# Insert team members
members = [
    ('Arushad Waheed', 'arushad@example.com'),
    ('Shaan Mohamed', 'shaan@example.com'),
    ('Mohamed Shaaif', 'shaaif@example.com'),
    ('Mohamed Ayaan', 'ayaan@example.com')
]

for m in members:
    c.execute('INSERT OR IGNORE INTO members (name, email) VALUES (?, ?)', m)

# Save changes and close
conn.commit()
conn.close()

print("Database setup complete!")