"""
SQLite Fallback Engine — Brahmo local mode
Automatically activated when Supabase keys are default or missing.
Implements standard Supabase Client syntax over SQLite with triggers
that raise matching "permission denied" errors for UPDATE/DELETE.
"""
import os
import json
import sqlite3
import uuid
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brahmo_local.db")

def init_local_db():
    """Create local SQLite database with schemas and triggers mimicking PostgreSQL."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Create tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS organizations (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        config TEXT DEFAULT '{}',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_nodes (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        type TEXT NOT NULL CHECK (type IN ('CONSTRAINT', 'DECISION', 'ANTI_PATTERN', 'FACT')),
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        importance REAL NOT NULL CHECK (importance BETWEEN 0.0 AND 1.0),
        status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN (
            'ACTIVE', 'REVIEW_REQUIRED', 'SUPERSEDED', 'EXPIRED', 'LEGAL_HOLD'
        )),
        superseded_by TEXT,
        department TEXT,
        compliance_tags TEXT DEFAULT '[]',
        valid_until TEXT,
        created_by TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (org_id) REFERENCES organizations(id),
        FOREIGN KEY (superseded_by) REFERENCES knowledge_nodes(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS edges (
        id TEXT PRIMARY KEY,
        source_id TEXT NOT NULL,
        target_id TEXT NOT NULL,
        edge_type TEXT NOT NULL CHECK (edge_type IN (
            'SUPPORTS', 'CONTRADICTS', 'SUPERSEDES', 'DERIVED_FROM', 'REQUIRES'
        )),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_id) REFERENCES knowledge_nodes(id),
        FOREIGN KEY (target_id) REFERENCES knowledge_nodes(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_log (
        id TEXT PRIMARY KEY,
        node_id TEXT,
        action TEXT NOT NULL CHECK (action IN (
            'CREATE', 'SUPERSEDE', 'STATUS_CHANGE', 'LEGAL_HOLD',
            'LEGAL_RELEASE', 'ACCESS_LOGGED', 'CASCADE_SKIP'
        )),
        old_value TEXT,
        new_value TEXT,
        actor_id TEXT NOT NULL,
        actor_role TEXT,
        org_id TEXT NOT NULL,
        reason TEXT,
        metadata TEXT DEFAULT '{}',
        timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (node_id) REFERENCES knowledge_nodes(id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        org_id TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('ADMIN', 'HOD', 'EDITOR', 'VIEWER')),
        department TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (org_id) REFERENCES organizations(id)
    );
    """)

    # ============================================================
    # Immutability Triggers (Database-Level REVOKE Protection)
    # ============================================================

    # Trigger to block deletes on knowledge_nodes
    cursor.execute("DROP TRIGGER IF EXISTS block_kn_delete;")
    cursor.execute("""
    CREATE TRIGGER block_kn_delete
    BEFORE DELETE ON knowledge_nodes
    FOR EACH ROW
    BEGIN
        SELECT RAISE(ABORT, 'permission denied for table knowledge_nodes');
    END;
    """)

    # Trigger to block updates on non-mutable columns in knowledge_nodes
    cursor.execute("DROP TRIGGER IF EXISTS block_kn_update;")
    cursor.execute("""
    CREATE TRIGGER block_kn_update
    BEFORE UPDATE ON knowledge_nodes
    FOR EACH ROW
    WHEN (
        OLD.id != NEW.id OR
        OLD.org_id != NEW.org_id OR
        OLD.type != NEW.type OR
        OLD.title != NEW.title OR
        OLD.content != NEW.content OR
        OLD.importance != NEW.importance OR
        OLD.department != NEW.department OR
        OLD.created_by != NEW.created_by OR
        OLD.created_at != NEW.created_at
    )
    BEGIN
        SELECT RAISE(ABORT, 'permission denied for table knowledge_nodes');
    END;
    """)

    # Trigger to block updates on audit_log
    cursor.execute("DROP TRIGGER IF EXISTS block_al_update;")
    cursor.execute("""
    CREATE TRIGGER block_al_update
    BEFORE UPDATE ON audit_log
    FOR EACH ROW
    BEGIN
        SELECT RAISE(ABORT, 'permission denied for table audit_log');
    END;
    """)

    # Trigger to block deletes on audit_log
    cursor.execute("DROP TRIGGER IF EXISTS block_al_delete;")
    cursor.execute("""
    CREATE TRIGGER block_al_delete
    BEFORE DELETE ON audit_log
    FOR EACH ROW
    BEGIN
        SELECT RAISE(ABORT, 'permission denied for table audit_log');
    END;
    """)

    # Seed check
    cursor.execute("SELECT COUNT(*) FROM organizations;")
    if cursor.fetchone()[0] == 0:
        seed_data(cursor)

    conn.commit()
    conn.close()

def seed_data(cursor):
    """Seed base data identical to seed.sql."""
    # Org
    cursor.execute("INSERT INTO organizations (id, name) VALUES ('supra', 'Supra Multi-Specialty Hospital');")

    # Users
    users = [
        ('U-MEERA', 'supra', 'Dr. Meera (HOD Medicine)', 'HOD', 'medicine'),
        ('U-VIKRAM', 'supra', 'Dr. Vikram (HOD Ortho)', 'HOD', 'ortho'),
        ('U-PRIYA', 'supra', 'Nurse Priya', 'VIEWER', 'ortho'),
        ('U-ANANYA', 'supra', 'Dr. Ananya (Junior)', 'EDITOR', 'medicine'),
        ('U-SURESH', 'supra', 'Admin Suresh (Compliance)', 'ADMIN', 'admin'),
    ]
    cursor.executemany("INSERT INTO users (id, org_id, name, role, department) VALUES (?, ?, ?, ?, ?);", users)

    # Knowledge Nodes
    nodes = [
        ('N-G01', 'supra', 'CONSTRAINT', 'Severe Sepsis Lactate Measurement Window', 'Measure lactate within 3 hours of presentation for suspected severe sepsis.', 0.95, 'ACTIVE', None, 'medicine', '["SCCM", "Sepsis-3"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-G02', 'supra', 'DECISION', 'Lactate > 2.0 mmol/L Treatment Guide', 'If lactate > 2.0 mmol/L, start aggressive fluid resuscitation (30 mL/kg crystalloid).', 0.90, 'ACTIVE', None, 'medicine', '["SCCM"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-G03', 'supra', 'DECISION', 'Lactate > 4.0 mmol/L Vasopressor Trigger', 'If lactate > 4.0 mmol/L or MAP < 65 mmHg after fluid resuscitation, initiate norepinephrine.', 0.98, 'ACTIVE', None, 'medicine', '["SCCM", "Sepsis-3"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-M01', 'supra', 'CONSTRAINT', 'Open Fracture Antibiotic Prophylaxis Window', 'Administer IV antibiotics within 3 hours of open fracture injury.', 0.95, 'ACTIVE', None, 'ortho', '["AAOS", "EAST"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M02', 'supra', 'DECISION', 'Open Fracture Gustilo Type I/II Antibiotic choice', 'For Gustilo Type I or II open fractures, administer 1st generation cephalosporin (Cefazolin).', 0.85, 'ACTIVE', None, 'ortho', '["AAOS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M03', 'supra', 'DECISION', 'Open Fracture Gustilo Type III Antibiotic choice', 'For Gustilo Type III open fractures, add aminoglycoside (Gentamicin) to Cefazolin.', 0.90, 'ACTIVE', None, 'ortho', '["AAOS", "EAST"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M04', 'supra', 'ANTI_PATTERN', 'Beta-Lactam Monotherapy for Gustilo Type III', 'Do NOT use cephalosporin monotherapy for Type III open fractures; high risk of Gram-negative infection.', 0.88, 'ACTIVE', None, 'ortho', '["AAOS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M05', 'supra', 'CONSTRAINT', 'Open Fracture Surgical Debridement Window', 'Perform surgical debridement of open fractures within 24 hours of injury.', 0.92, 'ACTIVE', None, 'ortho', '["AAOS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M06', 'supra', 'CONSTRAINT', 'Surgical Debridement Gustilo Type III 12hr Window', 'For Gustilo Type III open fractures, aim for debridement within 12 hours.', 0.90, 'ACTIVE', None, 'ortho', '["AAOS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M07', 'supra', 'DECISION', 'Gustilo Type III Wound Coverage Timeline', 'Achieve definitive soft tissue wound coverage for Type III fractures within 7 days.', 0.80, 'ACTIVE', None, 'ortho', '["AAOS", "BAPRAS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-M08', 'supra', 'FACT', 'Gustilo-Anderson Classification Criteria', 'Type I: Wound < 1cm; Type II: Wound 1-10cm; Type III: High energy, > 10cm, or extensive damage.', 0.70, 'ACTIVE', None, 'ortho', '["AAOS"]', '2027-12-31T23:59:59Z', 'U-VIKRAM'),
        ('N-O01', 'supra', 'CONSTRAINT', 'Critical Outpatient INR Lab Alert Window', 'Notify primary provider within 2 hours of receiving an outpatient INR result > 5.0.', 0.95, 'ACTIVE', None, 'medicine', '["Joint Commission"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-O02', 'supra', 'DECISION', 'INR 5.0 to 9.0 Management Guideline', 'For INR 5.0 to 9.0 without bleeding, hold 1-2 doses of Warfarin, monitor, do NOT routinely give Vitamin K.', 0.85, 'ACTIVE', None, 'medicine', '["CHEST 2012"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-O03', 'supra', 'DECISION', 'INR > 9.0 Emergency Management Guideline', 'For INR > 9.0 without bleeding, hold Warfarin, administer oral Vitamin K (2.5-5 mg).', 0.90, 'ACTIVE', None, 'medicine', '["CHEST 2012"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
        ('N-O04', 'supra', 'ANTI_PATTERN', 'Routine Vitamin K for INR < 5.0', 'Do NOT administer Vitamin K for INR < 5.0 without bleeding; elevates risk of Warfarin resistance.', 0.80, 'ACTIVE', None, 'medicine', '["CHEST"]', '2027-12-31T23:59:59Z', 'U-MEERA'),
    ]
    cursor.executemany("""
    INSERT INTO knowledge_nodes (id, org_id, type, title, content, importance, status, superseded_by, department, compliance_tags, valid_until, created_by)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, [(n[0], n[1], n[2], n[3], n[4], n[5], n[6], n[7], n[8], n[9], n[10], n[11]) for n in nodes])

    # Edges
    edges = [
        ('E-01', 'N-G02', 'N-G01', 'DERIVED_FROM'),
        ('E-02', 'N-G03', 'N-G02', 'DERIVED_FROM'),
        ('E-03', 'N-M02', 'N-M01', 'DERIVED_FROM'),
        ('E-04', 'N-M03', 'N-M02', 'CONTRADICTS'),
        ('E-05', 'N-M04', 'N-M02', 'CONTRADICTS'),
        ('E-06', 'N-M06', 'N-M05', 'DERIVED_FROM'),
        ('E-07', 'N-M07', 'N-M06', 'DERIVED_FROM'),
        ('E-08', 'N-O02', 'N-O01', 'DERIVED_FROM'),
        ('E-09', 'N-O03', 'N-O02', 'DERIVED_FROM'),
        ('E-10', 'N-O04', 'N-O02', 'CONTRADICTS'),
    ]
    cursor.executemany("INSERT INTO edges (id, source_id, target_id, edge_type) VALUES (?, ?, ?, ?);", edges)

    # Initial Audit Trail
    audits = [
        (str(uuid.uuid4()), 'N-G01', 'CREATE', None, 'Measure lactate within 3 hours of presentation for suspected severe sepsis.', 'U-MEERA', 'HOD', 'supra', 'Initial seed upload', '{}'),
        (str(uuid.uuid4()), 'N-M01', 'CREATE', None, 'Administer IV antibiotics within 3 hours of open fracture injury.', 'U-VIKRAM', 'HOD', 'supra', 'Initial seed upload', '{}'),
        (str(uuid.uuid4()), 'N-M08', 'CREATE', None, 'Type I: Wound < 1cm; Type II: Wound 1-10cm; Type III: High energy, > 10cm, or extensive damage.', 'U-VIKRAM', 'HOD', 'supra', 'Initial seed upload', '{}'),
    ]
    cursor.executemany("""
    INSERT INTO audit_log (id, node_id, action, old_value, new_value, actor_id, actor_role, org_id, reason, metadata)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, audits)


class SQLiteQueryBuilder:
    def __init__(self, table_name):
        self.table_name = table_name
        self.filters = []
        self.order_by_col = None
        self.order_desc = False
        self.limit_val = None
        self.update_data = None
        self.insert_data = None
        self.delete_flag = False

    def select(self, cols="*"):
        return self

    def eq(self, col, val):
        self.filters.append((col, "=", val))
        return self

    def lte(self, col, val):
        self.filters.append((col, "<=", val))
        return self

    def gte(self, col, val):
        self.filters.append((col, ">=", val))
        return self

    def in_(self, col, vals):
        self.filters.append((col, "IN", vals))
        return self

    def order(self, col, desc=False):
        self.order_by_col = col
        self.order_desc = desc
        return self

    def limit(self, limit):
        self.limit_val = limit
        return self

    def insert(self, data):
        self.insert_data = data
        return self

    def update(self, data):
        self.update_data = data
        return self

    def delete(self):
        self.delete_flag = True
        return self

    def execute(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")

        try:
            if self.insert_data:
                # Handle single or multiple insert
                if isinstance(self.insert_data, list):
                    for item in self.insert_data:
                        # auto-gen uuid if missing
                        if "id" not in item and self.table_name in ["audit_log", "edges"]:
                            item["id"] = str(uuid.uuid4())
                        keys = list(item.keys())
                        placeholders = ",".join(["?"] * len(keys))
                        # convert lists/dicts to json
                        vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in item.values()]
                        query = f"INSERT INTO {self.table_name} ({','.join(keys)}) VALUES ({placeholders})"
                        cursor.execute(query, vals)
                else:
                    item = self.insert_data
                    if "id" not in item and self.table_name in ["audit_log", "edges"]:
                        item["id"] = str(uuid.uuid4())
                    keys = list(item.keys())
                    placeholders = ",".join(["?"] * len(keys))
                    vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in item.values()]
                    query = f"INSERT INTO {self.table_name} ({','.join(keys)}) VALUES ({placeholders})"
                    cursor.execute(query, vals)
                conn.commit()
                class MockResult:
                    def __init__(self):
                        self.data = []
                return MockResult()

            elif self.update_data:
                keys = list(self.update_data.keys())
                set_clause = ", ".join([f"{k} = ?" for k in keys])
                vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in self.update_data.values()]
                
                # build WHERE
                where_clause = ""
                where_vals = []
                if self.filters:
                    where_clauses = []
                    for col, op, val in self.filters:
                        where_clauses.append(f"{col} {op} ?")
                        where_vals.append(val)
                    where_clause = " WHERE " + " AND ".join(where_clauses)
                
                query = f"UPDATE {self.table_name} SET {set_clause} {where_clause}"
                cursor.execute(query, vals + where_vals)
                conn.commit()
                class MockResult:
                    def __init__(self):
                        self.data = []
                return MockResult()

            elif self.delete_flag:
                where_clause = ""
                where_vals = []
                if self.filters:
                    where_clauses = []
                    for col, op, val in self.filters:
                        where_clauses.append(f"{col} {op} ?")
                        where_vals.append(val)
                    where_clause = " WHERE " + " AND ".join(where_clauses)
                
                query = f"DELETE FROM {self.table_name} {where_clause}"
                cursor.execute(query, where_vals)
                conn.commit()
                class MockResult:
                    def __init__(self):
                        self.data = []
                return MockResult()

            else:
                # SELECT
                where_clause = ""
                where_vals = []
                if self.filters:
                    where_clauses = []
                    for col, op, val in self.filters:
                        if op == "IN":
                            placeholders = ",".join(["?"] * len(val))
                            where_clauses.append(f"{col} IN ({placeholders})")
                            where_vals.extend(val)
                        else:
                            where_clauses.append(f"{col} {op} ?")
                            where_vals.append(val)
                    where_clause = " WHERE " + " AND ".join(where_clauses)

                order_clause = ""
                if self.order_by_col:
                    order_clause = f" ORDER BY {self.order_by_col} " + ("DESC" if self.order_desc else "ASC")

                limit_clause = ""
                if self.limit_val:
                    limit_clause = f" LIMIT {self.limit_val}"

                query = f"SELECT * FROM {self.table_name} {where_clause} {order_clause} {limit_clause}"
                cursor.execute(query, where_vals)
                rows = cursor.fetchall()
                
                # convert sqlite rows to list of dicts
                res = []
                for row in rows:
                    d = dict(row)
                    # deserialize json compliance_tags or config if present
                    if "compliance_tags" in d and d["compliance_tags"]:
                        try:
                            d["compliance_tags"] = json.loads(d["compliance_tags"])
                        except:
                            pass
                    if "config" in d and d["config"]:
                        try:
                            d["config"] = json.loads(d["config"])
                        except:
                            pass
                    if "metadata" in d and d["metadata"]:
                        try:
                            d["metadata"] = json.loads(d["metadata"])
                        except:
                            pass
                    res.append(d)

                class MockResult:
                    def __init__(self, data):
                        self.data = data
                return MockResult(res)

        except sqlite3.OperationalError as e:
            raise Exception(f"Database error: {str(e)}")
        finally:
            conn.close()


class MockSupabaseClient:
    """Mock client that exposes .table() exactly like Supabase python client."""
    def table(self, table_name):
        return SQLiteQueryBuilder(table_name)
