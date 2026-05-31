"""
Database configuration - TinyDB với MongoDB-like API wrapper
Thay thế MongoDB Atlas bằng TinyDB để chạy offline trên Python 3.13
"""
import os
from tinydb import TinyDB, Query

# Đường dẫn thư mục lưu database
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data")

# Tên database
DB_NAME = "nhandienkhuonmat"

# Tạo thư mục data nếu chưa có
os.makedirs(DB_PATH, exist_ok=True)


class TinyDBCollection:
    """MongoDB-like Collection wrapper for TinyDB"""
    
    def __init__(self, db_path, collection_name):
        self.db_file = os.path.join(db_path, f"{collection_name}.json")
        self._db = TinyDB(self.db_file)
        self._query = Query()
    
    def find(self, query=None):
        """Find documents matching query"""
        if query is None:
            return self._db.all()
        return self._filter_by_query(query)
    
    def find_one(self, query):
        """Find single document matching query"""
        results = self._filter_by_query(query)
        return results[0] if results else None
    
    def insert_one(self, document):
        """Insert a single document"""
        doc_id = self._db.insert(document)
        return type('InsertResult', (), {'inserted_id': doc_id})()
    
    def update_one(self, query, update, array_filters=None):
        """Update a single document with support for nested array updates"""
        doc = self.find_one(query)
        if not doc:
            return type('UpdateResult', (), {'modified_count': 0})()
        
        modified = False
        
        if "$set" in update:
            set_values = update["$set"]
            
            if array_filters:
                # Handle array_filters for nested array updates (MongoDB-style)
                # Example: {'dssinhvien_thamgia.$[elem].tgiancheck_in': time}
                # with array_filters=[{'elem.mssv': '123'}]
                
                # Extract filter condition (e.g., elem.mssv = '123')
                elem_filter_key = None
                elem_filter_value = None
                for af in array_filters:
                    for k, v in af.items():
                        if k.startswith("elem."):
                            elem_filter_key = k.replace("elem.", "")  # 'mssv'
                            elem_filter_value = v
                            break
                
                for set_key, set_value in set_values.items():
                    if "$[elem]" in set_key:
                        # Parse: 'dssinhvien_thamgia.$[elem].tgiancheck_in'
                        parts = set_key.split(".$[elem].")
                        array_field = parts[0]  # 'dssinhvien_thamgia'
                        nested_field = parts[1] if len(parts) > 1 else None  # 'tgiancheck_in'
                        
                        if array_field in doc and isinstance(doc[array_field], list):
                            for item in doc[array_field]:
                                # Check if this item matches the filter
                                if elem_filter_key and item.get(elem_filter_key) == elem_filter_value:
                                    if nested_field:
                                        item[nested_field] = set_value
                                        modified = True
                    else:
                        # Regular field update
                        doc[set_key] = set_value
                        modified = True
            else:
                # Simple $set without array_filters
                for key, value in set_values.items():
                    doc[key] = value
                    modified = True
        else:
            # Direct update (replace fields)
            for key, value in update.items():
                if not key.startswith("$"):
                    doc[key] = value
                    modified = True
        
        if modified:
            # Write the modified document back to database
            condition = self._build_query_condition(query)
            self._db.update(doc, condition)
        
        return type('UpdateResult', (), {'modified_count': 1 if modified else 0})()
    
    def delete_one(self, query):
        """Delete a single document"""
        condition = self._build_query_condition(query)
        removed = self._db.remove(condition)
        return type('DeleteResult', (), {'deleted_count': len(removed)})()
    # Thêm method update vào class TinyDBCollection
    def update(self, spec, document):
        """Update document matching spec"""
        condition = self._build_query_condition(spec)
        self._db.update(document, condition)
        return type('UpdateResult', (), {'modified_count': 1})()

    
    def count_documents(self, query=None):
        """Count documents matching query"""
        if query is None or query == {}:
            return len(self._db.all())
        return len(self._filter_by_query(query))
    
    def _filter_by_query(self, query):
        """Filter documents by MongoDB-style query"""
        if not query:
            return self._db.all()
        
        condition = self._build_query_condition(query)
        return self._db.search(condition)
    
    def _build_query_condition(self, query):
        """Build TinyDB query from MongoDB-style query"""
        conditions = []
        for key, value in query.items():
            if isinstance(value, dict):
                # Handle operators like $regex, $gte, $lte
                for op, op_value in value.items():
                    if op == "$regex":
                        import re
                        regex = re.compile(op_value, re.IGNORECASE if query.get("$options") == "i" else 0)
                        conditions.append(self._query[key].matches(regex.pattern))
                    elif op == "$gte":
                        conditions.append(self._query[key] >= op_value)
                    elif op == "$lte":
                        conditions.append(self._query[key] <= op_value)
            else:
                conditions.append(self._query[key] == value)
        
        if not conditions:
            return lambda x: True
        
        result = conditions[0]
        for cond in conditions[1:]:
            result = result & cond
        return result


class TinyDBDatabase:
    """MongoDB-like Database wrapper for TinyDB"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        self._collections = {}
    
    def __getitem__(self, collection_name):
        if collection_name not in self._collections:
            self._collections[collection_name] = TinyDBCollection(self.db_path, collection_name)
        return self._collections[collection_name]


# Global database instance
_database = None

def get_database():
    """Lấy database instance"""
    global _database
    if _database is None:
        db_path = os.path.join(DB_PATH, DB_NAME)
        os.makedirs(db_path, exist_ok=True)
        _database = TinyDBDatabase(db_path)
    return _database

# Connection string tương thích với code cũ (không sử dụng)
MONGO_URI = f"tinydb://{DB_PATH}"
