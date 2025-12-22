"""
Complete database initialization and migration script.
This script creates all tables with the latest schema and migrates existing data.
Run this to set up a fresh database or update an existing one.
"""
from sqlalchemy import create_engine, text, inspect
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)


def table_exists(table_name: str) -> bool:
    """Check if a table exists in the database."""
    inspector = inspect(engine)
    return table_name in inspector.get_table_names()


def column_exists(table_name: str, column_name: str) -> bool:
    """Check if a column exists in a table."""
    if not table_exists(table_name):
        return False
    inspector = inspect(engine)
    columns = [col['name'] for col in inspector.get_columns(table_name)]
    return column_name in columns


def upgrade():
    """Run all migrations to update database to latest schema."""
    with engine.connect() as conn:
        print("=" * 60)
        print("DATABASE MIGRATION - LATEST SCHEMA")
        print("=" * 60)
        
        # ========== TENANTS TABLE ==========
        print("\n[1/6] Updating tenants table...")
        if not table_exists('tenants'):
            conn.execute(text("""
                CREATE TABLE tenants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name VARCHAR(255) NOT NULL,
                    slug VARCHAR(100) UNIQUE NOT NULL,
                    domain VARCHAR(255),
                    subscription_plan VARCHAR NOT NULL,
                    subscription_status VARCHAR NOT NULL,
                    trial_ends_at TIMESTAMP,
                    subscription_ends_at TIMESTAMP,
                    ai_requests_limit INTEGER DEFAULT 100,
                    ai_requests_used INTEGER DEFAULT 0,
                    ai_requests_reset_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    storage_limit_mb INTEGER DEFAULT 1000,
                    storage_used_mb INTEGER DEFAULT 0,
                    max_users INTEGER DEFAULT 3,
                    max_leads INTEGER DEFAULT 1000,
                    settings TEXT,
                    features_enabled TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    is_verified BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    deleted_at TIMESTAMP,
                    billing_email VARCHAR(255),
                    support_email VARCHAR(255),
                    phone VARCHAR(50),
                    address_line1 VARCHAR(255),
                    address_line2 VARCHAR(255),
                    city VARCHAR(100),
                    state VARCHAR(100),
                    country VARCHAR(100),
                    postal_code VARCHAR(20)
                )
            """))
            conn.commit()
            print("  ✓ Created tenants table")
        else:
            print("  ⊘ Tenants table already exists")
            
            # Add missing columns to tenants table
            if not column_exists('tenants', 'domain'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN domain VARCHAR(255)"))
                conn.commit()
                print("  ✓ Added domain column")
            
            if not column_exists('tenants', 'trial_ends_at'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN trial_ends_at TIMESTAMP"))
                conn.commit()
                print("  ✓ Added trial_ends_at column")
            
            if not column_exists('tenants', 'subscription_ends_at'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN subscription_ends_at TIMESTAMP"))
                conn.commit()
                print("  ✓ Added subscription_ends_at column")
            
            if not column_exists('tenants', 'ai_requests_limit'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN ai_requests_limit INTEGER DEFAULT 100"))
                conn.commit()
                print("  ✓ Added ai_requests_limit column")
            
            if not column_exists('tenants', 'ai_requests_used'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN ai_requests_used INTEGER DEFAULT 0"))
                conn.commit()
                print("  ✓ Added ai_requests_used column")
            
            if not column_exists('tenants', 'ai_requests_reset_at'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN ai_requests_reset_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"))
                conn.commit()
                print("  ✓ Added ai_requests_reset_at column")
            
            if not column_exists('tenants', 'storage_limit_mb'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN storage_limit_mb INTEGER DEFAULT 1000"))
                conn.commit()
                print("  ✓ Added storage_limit_mb column")
            
            if not column_exists('tenants', 'storage_used_mb'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN storage_used_mb INTEGER DEFAULT 0"))
                conn.commit()
                print("  ✓ Added storage_used_mb column")
            
            if not column_exists('tenants', 'settings'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN settings TEXT"))
                conn.commit()
                print("  ✓ Added settings column")
            
            if not column_exists('tenants', 'features_enabled'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN features_enabled TEXT"))
                conn.commit()
                print("  ✓ Added features_enabled column")
            
            if not column_exists('tenants', 'is_active'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN is_active BOOLEAN DEFAULT 1"))
                conn.commit()
                print("  ✓ Added is_active column")
            
            if not column_exists('tenants', 'is_verified'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN is_verified BOOLEAN DEFAULT 0"))
                conn.commit()
                print("  ✓ Added is_verified column")
            
            if not column_exists('tenants', 'deleted_at'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN deleted_at TIMESTAMP"))
                conn.commit()
                print("  ✓ Added deleted_at column")
            
            if not column_exists('tenants', 'billing_email'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN billing_email VARCHAR(255)"))
                conn.commit()
                print("  ✓ Added billing_email column")
            
            if not column_exists('tenants', 'support_email'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN support_email VARCHAR(255)"))
                conn.commit()
                print("  ✓ Added support_email column")
            
            if not column_exists('tenants', 'phone'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN phone VARCHAR(50)"))
                conn.commit()
                print("  ✓ Added phone column")
            
            if not column_exists('tenants', 'address_line1'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN address_line1 VARCHAR(255)"))
                conn.commit()
                print("  ✓ Added address_line1 column")
            
            if not column_exists('tenants', 'address_line2'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN address_line2 VARCHAR(255)"))
                conn.commit()
                print("  ✓ Added address_line2 column")
            
            if not column_exists('tenants', 'city'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN city VARCHAR(100)"))
                conn.commit()
                print("  ✓ Added city column")
            
            if not column_exists('tenants', 'state'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN state VARCHAR(100)"))
                conn.commit()
                print("  ✓ Added state column")
            
            if not column_exists('tenants', 'country'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN country VARCHAR(100)"))
                conn.commit()
                print("  ✓ Added country column")
            
            if not column_exists('tenants', 'postal_code'):
                conn.execute(text("ALTER TABLE tenants ADD COLUMN postal_code VARCHAR(20)"))
                conn.commit()
                print("  ✓ Added postal_code column")
        
        # ========== USERS TABLE ==========
        print("\n[2/6] Updating users table...")
        if not table_exists('users'):
            conn.execute(text("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tenant_id INTEGER,
                    name VARCHAR NOT NULL,
                    email VARCHAR UNIQUE NOT NULL,
                    password_hash VARCHAR NOT NULL,
                    role VARCHAR NOT NULL,
                    tenant_role VARCHAR,
                    is_active BOOLEAN DEFAULT 1,
                    is_email_verified BOOLEAN DEFAULT 0,
                    last_login_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
                )
            """))
            conn.commit()
            print("  ✓ Created users table")
        else:
            print("  ⊘ Users table already exists")
            
            # Add missing columns to users table
            if not column_exists('users', 'tenant_role'):
                conn.execute(text("ALTER TABLE users ADD COLUMN tenant_role VARCHAR"))
                conn.commit()
                print("  ✓ Added tenant_role column")
            
            if not column_exists('users', 'is_active'):
                conn.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1"))
                conn.commit()
                print("  ✓ Added is_active column")
            
            if not column_exists('users', 'is_email_verified'):
                conn.execute(text("ALTER TABLE users ADD COLUMN is_email_verified BOOLEAN DEFAULT 0"))
                conn.commit()
                print("  ✓ Added is_email_verified column")
            
            if not column_exists('users', 'last_login_at'):
                conn.execute(text("ALTER TABLE users ADD COLUMN last_login_at TIMESTAMP"))
                conn.commit()
                print("  ✓ Added last_login_at column")
        
        # ========== LEADS TABLE ==========
        print("\n[3/6] Updating leads table...")
        if not table_exists('leads'):
            conn.execute(text("""
                CREATE TABLE leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tenant_id INTEGER NOT NULL,
                    name VARCHAR NOT NULL,
                    email VARCHAR NOT NULL,
                    phone VARCHAR,
                    company VARCHAR,
                    company_size INTEGER,
                    status VARCHAR NOT NULL,
                    lead_score INTEGER DEFAULT 0,
                    source VARCHAR,
                    assigned_to INTEGER,
                    notes TEXT,
                    source_id VARCHAR,
                    import_batch_id VARCHAR,
                    extra_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tenant_id) REFERENCES tenants(id),
                    FOREIGN KEY (assigned_to) REFERENCES users(id)
                )
            """))
            conn.commit()
            print("  ✓ Created leads table")
        else:
            print("  ⊘ Leads table already exists")
            
            # Add missing columns to leads table
            if not column_exists('leads', 'assigned_to'):
                conn.execute(text("ALTER TABLE leads ADD COLUMN assigned_to INTEGER"))
                conn.commit()
                print("  ✓ Added assigned_to column")
            
            if not column_exists('leads', 'source_id'):
                conn.execute(text("ALTER TABLE leads ADD COLUMN source_id VARCHAR"))
                conn.commit()
                print("  ✓ Added source_id column")
            
            if not column_exists('leads', 'import_batch_id'):
                conn.execute(text("ALTER TABLE leads ADD COLUMN import_batch_id VARCHAR"))
                conn.commit()
                print("  ✓ Added import_batch_id column")
            
            if not column_exists('leads', 'extra_data'):
                conn.execute(text("ALTER TABLE leads ADD COLUMN extra_data TEXT"))
                conn.commit()
                print("  ✓ Added extra_data column")
            
            if not column_exists('leads', 'company_size'):
                conn.execute(text("ALTER TABLE leads ADD COLUMN company_size INTEGER"))
                conn.commit()
                print("  ✓ Added company_size column")
        
        # ========== ACTIVITIES TABLE ==========
        print("\n[4/6] Updating activities table...")
        
        # Check if old schema exists
        old_schema = column_exists('activities', 'action')
        
        if old_schema:
            print("  → Detected old activities schema, migrating...")
            
            # Create backup of old data
            conn.execute(text("""
                CREATE TABLE activities_backup AS 
                SELECT * FROM activities
            """))
            conn.commit()
            print("  ✓ Created backup of existing activities")
            
            # Drop old table
            conn.execute(text("DROP TABLE activities"))
            conn.commit()
            print("  ✓ Dropped old activities table")
        
        if not table_exists('activities'):
            # Create new activities table with latest schema
            conn.execute(text("""
                CREATE TABLE activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lead_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    activity_type VARCHAR NOT NULL,
                    content VARCHAR NOT NULL,
                    extra_data TEXT,
                    created_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (lead_id) REFERENCES leads(id),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """))
            conn.commit()
            print("  ✓ Created activities table with new schema")
            
            # Migrate data from backup if it exists
            if old_schema:
                try:
                    conn.execute(text("""
                        INSERT INTO activities (id, lead_id, user_id, activity_type, content, created_at)
                        SELECT 
                            id,
                            lead_id,
                            performed_by as user_id,
                            CASE 
                                WHEN action LIKE '%email%' THEN 'EMAIL'
                                WHEN action LIKE '%call%' THEN 'CALL'
                                WHEN action LIKE '%note%' THEN 'NOTE'
                                WHEN action LIKE '%meeting%' THEN 'MEETING'
                                WHEN action LIKE '%status%' OR action LIKE '%converted%' THEN 'STATUS_CHANGE'
                                ELSE 'NOTE'
                            END as activity_type,
                            action as content,
                            timestamp as created_at
                        FROM activities_backup
                    """))
                    conn.commit()
                    
                    # Get count
                    result = conn.execute(text("SELECT COUNT(*) FROM activities"))
                    count = result.scalar()
                    print(f"  ✓ Migrated {count} activities from old schema")
                    
                    # Drop backup
                    conn.execute(text("DROP TABLE activities_backup"))
                    conn.commit()
                    print("  ✓ Cleaned up backup table")
                except Exception as e:
                    print(f"  ⚠ Migration warning: {e}")
        else:
            print("  ⊘ Activities table already exists with new schema")
        
        # Create indexes for activities
        try:
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_activities_lead_id ON activities(lead_id)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_activities_user_id ON activities(user_id)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_activities_created_at ON activities(created_at)"))
            conn.commit()
            print("  ✓ Created indexes on activities table")
        except Exception as e:
            print(f"  ⊘ Indexes already exist: {e}")
        
        # ========== AI_CONVERSATIONS TABLE ==========
        print("\n[5/6] Updating ai_conversations table...")
        if not table_exists('ai_conversations'):
            conn.execute(text("""
                CREATE TABLE ai_conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tenant_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    lead_id INTEGER,
                    query TEXT NOT NULL,
                    response TEXT NOT NULL,
                    model VARCHAR,
                    tokens_used INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tenant_id) REFERENCES tenants(id),
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    FOREIGN KEY (lead_id) REFERENCES leads(id)
                )
            """))
            conn.commit()
            print("  ✓ Created ai_conversations table")
        else:
            print("  ⊘ AI conversations table already exists")
        
        # ========== USER_TENANT_ROLES TABLE ==========
        print("\n[6/6] Updating user_tenant_roles table...")
        if not table_exists('user_tenant_roles'):
            conn.execute(text("""
                CREATE TABLE user_tenant_roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    tenant_id INTEGER NOT NULL,
                    role VARCHAR NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id),
                    FOREIGN KEY (tenant_id) REFERENCES tenants(id),
                    UNIQUE(user_id, tenant_id)
                )
            """))
            conn.commit()
            print("  ✓ Created user_tenant_roles table")
        else:
            print("  ⊘ User tenant roles table already exists")
        
        # ========== CREATE INDEXES ==========
        print("\n[INDEXES] Creating performance indexes...")
        indexes = [
            ("idx_users_tenant_id", "users", "tenant_id"),
            ("idx_users_email", "users", "email"),
            ("idx_leads_tenant_id", "leads", "tenant_id"),
            ("idx_leads_status", "leads", "status"),
            ("idx_leads_assigned_to", "leads", "assigned_to"),
            ("idx_leads_created_at", "leads", "created_at"),
            ("idx_ai_conversations_tenant_id", "ai_conversations", "tenant_id"),
            ("idx_ai_conversations_user_id", "ai_conversations", "user_id"),
        ]
        
        for idx_name, table, column in indexes:
            try:
                conn.execute(text(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {table}({column})"))
                conn.commit()
            except Exception:
                pass  # Index already exists
        
        print("  ✓ All indexes created")
        
        print("\n" + "=" * 60)
        print("✅ DATABASE MIGRATION COMPLETE")
        print("=" * 60)
        print("\nYour database is now up to date with the latest schema!")
        print("\nTables created/updated:")
        print("  • tenants")
        print("  • users")
        print("  • leads (with import tracking)")
        print("  • activities (new schema: activity_type, user_id, content)")
        print("  • ai_conversations")
        print("  • user_tenant_roles")
        print("\nYou can now start/restart your backend server.")


if __name__ == "__main__":
    print("Starting database migration...\n")
    upgrade()
