from django.core.management.base import BaseCommand
import mysql.connector
from django.conf import settings


class Command(BaseCommand):
    help = 'Create MySQL database if it does not exist'

    def handle(self, *args, **options):
        db_settings = settings.DATABASES['default']
        
        try:
            # Connect to MySQL server without specifying database
            connection = mysql.connector.connect(
                host=db_settings['HOST'],
                port=db_settings['PORT'],
                user=db_settings['USER'],
                password=db_settings['PASSWORD']
            )
            
            cursor = connection.cursor()
            
            # Create database if it doesn't exist
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_settings['NAME']}")
            
            self.stdout.write(
                self.style.SUCCESS(f'Database "{db_settings["NAME"]}" created successfully or already exists.')
            )
            
            cursor.close()
            connection.close()
            
        except mysql.connector.Error as err:
            self.stdout.write(
                self.style.ERROR(f'Error creating database: {err}')
            )
            self.stdout.write(
                self.style.WARNING('Please ensure MySQL server is running and credentials are correct.')
            )