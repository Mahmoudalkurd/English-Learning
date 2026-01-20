#!/usr/bin/env python3
"""
E-Learning Platform Setup Script
This script will automatically set up the database and create all necessary tables.
"""

import os
import sys
import subprocess

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully!")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error during {description}:")
        print(e.stderr)
        return False

def main():
    print("🎓 E-Learning Platform Setup")
    print("=" * 50)
    
    # Check if manage.py exists
    if not os.path.exists('manage.py'):
        print("❌ Error: manage.py not found. Please run this script from the project root directory.")
        sys.exit(1)
    
    # Step 1: Create database
    if not run_command('python manage.py setup_database', 'Creating MySQL database'):
        print("\n⚠️  Database creation failed. Please ensure:")
        print("   - MySQL server is running")
        print("   - Username and password are correct in settings.py")
        print("   - You have permission to create databases")
        response = input("\nDo you want to continue anyway? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    # Step 2: Make migrations
    if not run_command('python manage.py makemigrations', 'Creating database migrations'):
        print("❌ Failed to create migrations. Please check your models.")
        sys.exit(1)
    
    # Step 3: Apply migrations
    if not run_command('python manage.py migrate', 'Creating database tables'):
        print("❌ Failed to apply migrations. Please check your database connection.")
        sys.exit(1)
    
    # Step 4: Create superuser
    print("\n🔄 Creating admin user...")
    print("Please provide admin user details:")
    if not run_command('python manage.py createsuperuser', 'Creating admin user'):
        print("⚠️  Admin user creation failed or was skipped.")
    
    print("\n" + "=" * 50)
    print("🎉 Setup completed successfully!")
    print("\nTo start the server, run:")
    print("   python manage.py runserver")
    print("\nThen visit: http://127.0.0.1:8000/")
    print("Admin panel: http://127.0.0.1:8000/admin/")

if __name__ == '__main__':
    main()