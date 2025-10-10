"""
Setup script for Baseball Analytics application
"""
import subprocess
import sys
import os

def create_virtual_environment():
    """Create Python virtual environment"""
    print("Creating virtual environment...")
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✓ Virtual environment created successfully")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to create virtual environment: {e}")
        return False
    return True

def install_requirements():
    """Install required packages"""
    print("Installing required packages...")
    
    # Determine the correct pip path based on OS
    if os.name == 'nt':  # Windows
        pip_path = os.path.join("venv", "Scripts", "pip")
    else:  # Unix/Linux/macOS
        pip_path = os.path.join("venv", "bin", "pip")
    
    try:
        subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
        print("✓ Requirements installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install requirements: {e}")
        return False
    return True

def initialize_database():
    """Initialize database and create tables"""
    print("Initializing database...")
    try:
        # Import and run database initialization
        from database import execute_table_creation
        execute_table_creation()
        print("✓ Database initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize database: {e}")
        return False
    return True

def create_env_file():
    """Create .env file from example if it doesn't exist"""
    if not os.path.exists('.env'):
        print("Creating .env file...")
        try:
            with open('.env.example', 'r') as example:
                content = example.read()
            with open('.env', 'w') as env_file:
                env_file.write(content)
            print("✓ .env file created from example")
        except Exception as e:
            print(f"✗ Failed to create .env file: {e}")
            return False
    else:
        print("✓ .env file already exists")
    return True

def main():
    """Main setup function"""
    print("Setting up Baseball Analytics application...")
    print("=" * 50)
    
    steps = [
        ("Creating virtual environment", create_virtual_environment),
        ("Installing requirements", install_requirements),
        ("Creating environment file", create_env_file),
        ("Initializing database", initialize_database),
    ]
    
    for step_name, step_func in steps:
        if not step_func():
            print(f"\n✗ Setup failed at: {step_name}")
            sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✓ Setup completed successfully!")
    print("\nTo activate the virtual environment:")
    if os.name == 'nt':  # Windows
        print("  venv\\Scripts\\activate")
    else:  # Unix/Linux/macOS
        print("  source venv/bin/activate")
    print("\nTo run the application:")
    print("  python app.py")

if __name__ == '__main__':
    main()