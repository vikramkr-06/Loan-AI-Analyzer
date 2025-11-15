"""
Database Helper Utilities
Safe JSON handling for file-based database
"""

import json
import os
from datetime import datetime
import shutil


class JSONDatabase:
    """
    Simple JSON file-based database with safe operations
    """
    
    def __init__(self, db_path='data/applications.json'):
        """
        Initialize database
        
        Args:
            db_path (str): Path to JSON database file
        """
        self.db_path = db_path
        self.ensure_database_exists()
    
    
    def ensure_database_exists(self):
        """Ensure database file exists and is valid"""
        try:
            # Create directory if needed
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            # Create file if doesn't exist
            if not os.path.exists(self.db_path):
                self.write([])
            else:
                # Validate existing file
                self.read()
        except Exception as e:
            print(f"Error ensuring database exists: {str(e)}")
            self.write([])
    
    
    def read(self):
        """
        Read data from database
        
        Returns:
            list: Database contents
        """
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            if not content:
                return []
            
            data = json.loads(content)
            
            if not isinstance(data, list):
                print(f"Warning: Database is not a list, got {type(data)}")
                return []
            
            return data
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {str(e)}")
            self._backup_corrupted()
            return []
        except FileNotFoundError:
            return []
        except Exception as e:
            print(f"Error reading database: {str(e)}")
            return []
    
    
    def write(self, data):
        """
        Write data to database
        
        Args:
            data (list): Data to write
        
        Returns:
            bool: Success status
        """
        try:
            # Validate input
            if not isinstance(data, list):
                print(f"Error: Data must be a list, got {type(data)}")
                return False
            
            # Write to temp file first
            temp_path = self.db_path + '.tmp'
            
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Move temp file to actual file
            shutil.move(temp_path, self.db_path)
            
            return True
            
        except Exception as e:
            print(f"Error writing database: {str(e)}")
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return False
    
    
    def insert(self, record):
        """
        Insert a record into database
        
        Args:
            record (dict): Record to insert
        
        Returns:
            bool: Success status
        """
        try:
            data = self.read()
            data.append(record)
            return self.write(data)
        except Exception as e:
            print(f"Error inserting record: {str(e)}")
            return False
    
    
    def find_by_id(self, record_id, id_field='application_id'):
        """
        Find a record by ID
        
        Args:
            record_id (str): ID to search for
            id_field (str): Field name containing ID
        
        Returns:
            dict or None: Found record or None
        """
        try:
            data = self.read()
            for record in data:
                if record.get(id_field) == record_id:
                    return record
            return None
        except Exception as e:
            print(f"Error finding record: {str(e)}")
            return None
    
    
    def delete_by_id(self, record_id, id_field='application_id'):
        """
        Delete a record by ID
        
        Args:
            record_id (str): ID to delete
            id_field (str): Field name containing ID
        
        Returns:
            bool: Success status
        """
        try:
            data = self.read()
            original_count = len(data)
            
            data = [r for r in data if r.get(id_field) != record_id]
            
            if len(data) == original_count:
                return False  # No record found
            
            return self.write(data)
        except Exception as e:
            print(f"Error deleting record: {str(e)}")
            return False
    
    
    def update_by_id(self, record_id, updates, id_field='application_id'):
        """
        Update a record by ID
        
        Args:
            record_id (str): ID to update
            updates (dict): Fields to update
            id_field (str): Field name containing ID
        
        Returns:
            bool: Success status
        """
        try:
            data = self.read()
            found = False
            
            for i, record in enumerate(data):
                if record.get(id_field) == record_id:
                    data[i].update(updates)
                    found = True
                    break
            
            if not found:
                return False
            
            return self.write(data)
        except Exception as e:
            print(f"Error updating record: {str(e)}")
            return False
    
    
    def _backup_corrupted(self):
        """Create backup of corrupted database"""
        try:
            if os.path.exists(self.db_path):
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = f"{self.db_path}.backup_{timestamp}"
                shutil.copy2(self.db_path, backup_path)
                print(f"Corrupted database backed up to: {backup_path}")
            
            # Create new empty database
            self.write([])
        except Exception as e:
            print(f"Error backing up database: {str(e)}")


# Example usage
if __name__ == "__main__":
    # Create database instance
    db = JSONDatabase('data/test_applications.json')
    
    # Insert a record
    record = {
        'application_id': 'APP001',
        'timestamp': datetime.now().isoformat(),
        'applicant_name': 'John Doe',
        'eligibility': 'Eligible'
    }
    
    success = db.insert(record)
    print(f"Insert: {'✅' if success else '❌'}")
    
    # Find record
    found = db.find_by_id('APP001')
    print(f"Find: {found}")
    
    # Update record
    success = db.update_by_id('APP001', {'eligibility': 'Not Eligible'})
    print(f"Update: {'✅' if success else '❌'}")
    
    # Read all
    all_records = db.read()
    print(f"All records: {all_records}")
    
    # Delete record
    success = db.delete_by_id('APP001')
    print(f"Delete: {'✅' if success else '❌'}")