#!/usr/bin/env python3
"""
Storage Module - Handles persistent storage of test results
"""

import json
import csv
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Make pandas optional
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


class ResultStorage:
    """Handles storing results in multiple formats"""
    
    def __init__(self, session_dir: Path, enable_master_db: bool = True):
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.enable_master_db = enable_master_db
        
        # Initialize database
        self.db_path = self.session_dir / "results.db"
        self._init_database()
        
        # File paths
        self.raw_json_path = self.session_dir / "raw_responses.json"
        self.results_csv_path = self.session_dir / "results.csv" 
        self.summary_json_path = self.session_dir / "summary.json"
        
        # Initialize connection to master database if enabled
        if self.enable_master_db:
            self.master_db_path = Path.home() / "chashka_results" / "master_results.db"
            if self.master_db_path.exists():
                self.has_master_db = True
            else:
                # Create master storage if it doesn't exist
                create_permanent_storage()
                self.has_master_db = True
    
    def _init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create table for test results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                session_id TEXT NOT NULL,
                model TEXT NOT NULL,
                test_id TEXT NOT NULL,
                test_category TEXT NOT NULL,
                question TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                raw_response TEXT NOT NULL,
                processed_response TEXT,
                correct BOOLEAN NOT NULL,
                confidence REAL NOT NULL,
                response_time REAL NOT NULL,
                tokens_used INTEGER,
                error TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create table for session metadata
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                start_time TEXT NOT NULL,
                end_time TEXT,
                models TEXT NOT NULL,
                total_tests INTEGER,
                completed_tests INTEGER,
                config TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_raw_response(
        self, 
        session_id: str,
        model: str, 
        test_id: str, 
        test_category: str,
        question: str,
        expected_answer: str,
        raw_response: str,
        processed_response: str,
        correct: bool, 
        confidence: float,
        response_time: float,
        tokens_used: int = 0,
        error: Optional[str] = None
    ):
        """Save individual test result to all storage formats"""
        
        timestamp = datetime.now().isoformat()
        
        # Save to SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO test_results 
            (timestamp, session_id, model, test_id, test_category, question, 
             expected_answer, raw_response, processed_response, correct, 
             confidence, response_time, tokens_used, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            timestamp, session_id, model, test_id, test_category, question,
            expected_answer, raw_response, processed_response, correct,
            confidence, response_time, tokens_used, error
        ))
        conn.commit()
        conn.close()
        
        # Also save to master database if enabled
        if self.enable_master_db and self.has_master_db:
            master_conn = sqlite3.connect(self.master_db_path)
            master_cursor = master_conn.cursor()
            master_cursor.execute('''
                INSERT INTO all_results 
                (session_id, timestamp, model, test_id, test_category, question, 
                 expected_answer, raw_response, processed_response, correct, 
                 confidence, response_time, tokens_used, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                session_id, timestamp, model, test_id, test_category, question,
                expected_answer, raw_response, processed_response, correct,
                confidence, response_time, tokens_used, error
            ))
            master_conn.commit()
            master_conn.close()
        
        # Append to JSON file (raw responses)
        raw_data = {
            "timestamp": timestamp,
            "session_id": session_id,
            "model": model,
            "test_id": test_id,
            "test_category": test_category,
            "question": question,
            "expected_answer": expected_answer,
            "raw_response": raw_response,
            "processed_response": processed_response,
            "correct": correct,
            "confidence": confidence,
            "response_time": response_time,
            "tokens_used": tokens_used,
            "error": error
        }
        
        # Load existing data or create new
        if self.raw_json_path.exists():
            with open(self.raw_json_path, 'r') as f:
                data = json.load(f)
        else:
            data = {"responses": []}
        
        data["responses"].append(raw_data)
        
        with open(self.raw_json_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Append to CSV
        csv_data = {
            "timestamp": timestamp,
            "session_id": session_id,
            "model": model,
            "test_id": test_id,
            "test_category": test_category,
            "correct": correct,
            "confidence": confidence,
            "response_time": response_time,
            "tokens_used": tokens_used,
            "has_error": error is not None,
            "error_type": str(type(error).__name__) if error else None
        }
        
        # Write CSV header if file doesn't exist
        file_exists = self.results_csv_path.exists()
        with open(self.results_csv_path, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=csv_data.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(csv_data)
    
    def save_session_metadata(
        self, 
        session_id: str, 
        models: List[str],
        config: Dict,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        total_tests: int = 0,
        completed_tests: int = 0
    ):
        """Save session metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO sessions 
            (session_id, start_time, end_time, models, total_tests, completed_tests, config)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            session_id, 
            start_time or datetime.now().isoformat(),
            end_time,
            json.dumps(models),
            total_tests,
            completed_tests,
            json.dumps(config)
        ))
        conn.commit()
        conn.close()
    
    def get_session_results(self, session_id: str) -> List[Dict]:
        """Get all results for a session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM test_results WHERE session_id = ? ORDER BY timestamp
        ''', (session_id,))
        
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    def get_all_sessions(self) -> List[Dict]:
        """Get all session metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM sessions ORDER BY created_at DESC')
        
        columns = [desc[0] for desc in cursor.description]
        sessions = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return sessions
    
    def export_to_excel(self, output_path: Optional[Path] = None) -> Path:
        """Export all results to Excel with multiple sheets"""
        if not HAS_PANDAS:
            raise ImportError("pandas is required for Excel export. Install with: pip install pandas openpyxl")
            
        if output_path is None:
            output_path = self.session_dir / "complete_results.xlsx"
        
        conn = sqlite3.connect(self.db_path)
        
        # Load data into DataFrames
        results_df = pd.read_sql_query('SELECT * FROM test_results', conn)
        sessions_df = pd.read_sql_query('SELECT * FROM sessions', conn)
        
        conn.close()
        
        # Create Excel file with multiple sheets
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            results_df.to_excel(writer, sheet_name='Test Results', index=False)
            sessions_df.to_excel(writer, sheet_name='Sessions', index=False)
            
            # Create summary sheet
            if not results_df.empty:
                summary_df = results_df.groupby(['model', 'test_category']).agg({
                    'correct': ['count', 'sum', 'mean'],
                    'response_time': 'mean',
                    'confidence': 'mean',
                    'tokens_used': 'mean'
                }).round(3)
                
                summary_df.to_excel(writer, sheet_name='Summary')
        
        return output_path
    
    def create_backup(self) -> Path:
        """Create a backup of all data"""
        backup_dir = self.session_dir.parent / "backups" / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy database
        if self.db_path.exists():
            import shutil
            shutil.copy2(self.db_path, backup_dir / "results.db")
        
        # Copy JSON and CSV files
        for file_path in [self.raw_json_path, self.results_csv_path, self.summary_json_path]:
            if file_path.exists():
                import shutil
                shutil.copy2(file_path, backup_dir / file_path.name)
        
        return backup_dir
    
    def get_model_performance_history(self, model: str) -> Dict:
        """Get historical performance for a model"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                session_id,
                test_category,
                COUNT(*) as total_tests,
                SUM(CASE WHEN correct THEN 1 ELSE 0 END) as correct_tests,
                AVG(confidence) as avg_confidence,
                AVG(response_time) as avg_response_time
            FROM test_results 
            WHERE model = ?
            GROUP BY session_id, test_category
            ORDER BY session_id
        ''', (model,))
        
        results = cursor.fetchall()
        conn.close()
        
        return {
            "model": model,
            "history": [
                {
                    "session_id": row[0],
                    "test_category": row[1],
                    "total_tests": row[2],
                    "correct_tests": row[3],
                    "accuracy": row[3] / row[2] if row[2] > 0 else 0,
                    "avg_confidence": row[4],
                    "avg_response_time": row[5]
                }
                for row in results
            ]
        }


def create_permanent_storage(base_dir: str = "chashka_results") -> Path:
    """Create permanent storage directory structure"""
    base_path = Path.home() / base_dir
    base_path.mkdir(parents=True, exist_ok=True)
    
    # Create subdirectories
    (base_path / "sessions").mkdir(exist_ok=True)
    (base_path / "backups").mkdir(exist_ok=True)
    (base_path / "exports").mkdir(exist_ok=True)
    (base_path / "archive").mkdir(exist_ok=True)
    
    # Create a master database for all sessions
    master_db_path = base_path / "master_results.db"
    if not master_db_path.exists():
        conn = sqlite3.connect(master_db_path)
        cursor = conn.cursor()
        
        # Create comprehensive tables for cross-session analysis
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS all_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                model TEXT NOT NULL,
                test_id TEXT NOT NULL,
                test_category TEXT NOT NULL,
                question TEXT NOT NULL,
                expected_answer TEXT NOT NULL,
                raw_response TEXT NOT NULL,
                processed_response TEXT,
                correct BOOLEAN NOT NULL,
                confidence REAL NOT NULL,
                response_time REAL NOT NULL,
                tokens_used INTEGER,
                error TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS all_sessions (
                session_id TEXT PRIMARY KEY,
                start_time TEXT NOT NULL,
                end_time TEXT,
                models TEXT NOT NULL,
                total_tests INTEGER,
                completed_tests INTEGER,
                overall_accuracy REAL,
                config TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes for faster queries
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_model ON all_results(model)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_session ON all_results(session_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON all_results(test_category)')
        
        conn.commit()
        conn.close()
    
    return base_path


if __name__ == "__main__":
    # Test the storage system
    session_dir = Path("test_session")
    storage = ResultStorage(session_dir)
    
    # Test saving a result
    storage.save_raw_response(
        session_id="test_001",
        model="test-model",
        test_id="test_001",
        test_category="spatial",
        question="Test question?",
        expected_answer="Test answer",
        raw_response="This is a test response from the model",
        processed_response="test response",
        correct=True,
        confidence=0.85,
        response_time=1.2,
        tokens_used=25
    )
    
    # Test session metadata
    storage.save_session_metadata(
        session_id="test_001",
        models=["test-model"],
        config={"retries": 3, "timeout": 30},
        total_tests=1,
        completed_tests=1
    )
    
    print("✓ Storage test completed")
    print(f"✓ Database created at: {storage.db_path}")
    print(f"✓ Raw JSON at: {storage.raw_json_path}")
    print(f"✓ CSV at: {storage.results_csv_path}")