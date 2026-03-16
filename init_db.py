from database import DatabaseManager

def init_database():
    """Initialize the PostgreSQL database"""
    print("Initializing database...")
    db_manager = DatabaseManager()
    
    try:
        # Create tables
        db_manager.init_db()
        print("Database tables created successfully!")
        
        # Test database connection
        test_workflow = {
            'id': 'test',
            'name': 'Test Workflow',
            'description': 'Test workflow for database initialization',
            'nodes': []
        }
        
        # Try to create a test workflow
        if db_manager.create_workflow(test_workflow['name'], test_workflow['description'], test_workflow['nodes']):
            print("Database connection test successful!")
            # Clean up test data
            db_manager.delete_workflow('test')
        else:
            print("Failed to create test workflow!")
            
    except Exception as e:
        print(f"Error initializing database: {e}")
        print("\nPlease make sure:")
        print("1. PostgreSQL is installed and running")
        print("2. The database 'promptforge' exists")
        print("3. The .env file contains correct database credentials")
        print("\nTo create the database, run:")
        print("createdb promptforge")

if __name__ == "__main__":
    init_database()