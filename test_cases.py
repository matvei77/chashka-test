#!/usr/bin/env python3
"""
Test Cases Module - Loads and manages test cases for Chashka Test Suite
"""

import json
import random
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set
import yaml


class TestCategory(Enum):
    """Categories of test cases"""
    SPATIAL_POSITION = "spatial_position"
    SHAPE_RECOGNITION = "shape_recognition"
    MOVEMENT_PATTERN = "movement_pattern"
    GEOMETRIC_REASONING = "geometric_reasoning"
    LOGICAL_DEDUCTION = "logical_deduction"
    METAPHORICAL_THINKING = "metaphorical_thinking"


class Difficulty(Enum):
    """Difficulty levels"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass
class TestCase:
    """Individual test case"""
    id: str
    category: TestCategory
    difficulty: Difficulty
    language: str
    question: str
    answer: str
    answer_variants: List[str] = field(default_factory=list)
    explanation: str = ""
    requires_spatial_reasoning: bool = True
    max_tokens: int = 100
    
    def __post_init__(self):
        """Convert string enums to proper enum types if needed"""
        if isinstance(self.category, str):
            self.category = TestCategory(self.category)
        if isinstance(self.difficulty, str):
            self.difficulty = Difficulty(self.difficulty)
    
    def get_prompt(self) -> str:
        """Generate prompt for LLM"""
        prompt = f"""Please solve this riddle or puzzle. Provide only the answer, be concise.

Question: {self.question}

Think step by step if needed, but provide a clear, brief answer."""
        
        if self.language == "ru":
            prompt = f"""Пожалуйста, решите эту загадку или головоломку. Дайте только ответ, будьте кратки.

Вопрос: {self.question}

Подумайте пошагово если нужно, но дайте ясный, краткий ответ."""
        
        return prompt
    
    def evaluate_response(self, response: str) -> bool:
        """Check if the response is correct"""
        if not response:
            return False
        
        # Clean and normalize the response
        response_lower = response.lower().strip()
        response_clean = re.sub(r'[^\w\s]', '', response_lower)
        
        # Check main answer
        answer_lower = self.answer.lower()
        if answer_lower in response_lower or answer_lower in response_clean:
            return True
        
        # Check answer variants
        for variant in self.answer_variants:
            variant_lower = variant.lower()
            variant_clean = re.sub(r'[^\w\s]', '', variant_lower)
            
            if variant_lower in response_lower or variant_clean in response_clean:
                return True
            
            # Check if key words from variant are in response
            variant_words = set(variant_clean.split())
            response_words = set(response_clean.split())
            
            if len(variant_words) > 0 and variant_words.issubset(response_words):
                return True
        
        return False
    
    def get_confidence_score(self, response: str) -> float:
        """Calculate confidence score based on response quality"""
        if not response:
            return 0.0
        
        score = 0.0
        response_lower = response.lower().strip()
        
        # Direct match with answer
        if self.answer.lower() in response_lower:
            score = 1.0
        else:
            # Partial matching with variants
            for variant in self.answer_variants:
                if variant.lower() in response_lower:
                    score = max(score, 0.9)
                    break
            
            # Word-based matching
            if score < 0.9:
                answer_words = set(self.answer.lower().split())
                response_words = set(response_lower.split())
                
                if answer_words:
                    overlap = len(answer_words.intersection(response_words))
                    score = max(score, overlap / len(answer_words))
        
        # Penalize very long responses (likely explanations instead of answers)
        if len(response) > 500:
            score *= 0.8
        elif len(response) > 300:
            score *= 0.9
        
        return min(score, 1.0)


class TestSuite:
    """Manages collection of test cases"""
    
    def __init__(self, test_file: str = "test_cases.json"):
        self.test_cases: List[TestCase] = []
        self.categories: Dict[TestCategory, List[TestCase]] = {}
        self.difficulties: Dict[Difficulty, List[TestCase]] = {}
        
        # Load default test cases
        self.load_tests(test_file)
    
    def load_tests(self, test_file: str) -> None:
        """Load test cases from JSON file"""
        test_path = Path(test_file)
        
        if not test_path.exists():
            print(f"Warning: Test file {test_file} not found")
            return
        
        with open(test_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        for test_data in data.get('test_cases', []):
            try:
                test_case = TestCase(**test_data)
                self.add_test(test_case)
            except Exception as e:
                print(f"Error loading test {test_data.get('id', 'unknown')}: {e}")
    
    def add_test(self, test_case: TestCase) -> None:
        """Add a test case to the suite"""
        self.test_cases.append(test_case)
        
        # Organize by category
        if test_case.category not in self.categories:
            self.categories[test_case.category] = []
        self.categories[test_case.category].append(test_case)
        
        # Organize by difficulty
        if test_case.difficulty not in self.difficulties:
            self.difficulties[test_case.difficulty] = []
        self.difficulties[test_case.difficulty].append(test_case)
    
    def add_custom_test(self, test_case: TestCase) -> None:
        """Add a custom test case"""
        test_case.id = f"custom_{len(self.test_cases) + 1:03d}"
        self.add_test(test_case)
    
    def get_all_tests(self) -> List[TestCase]:
        """Get all test cases"""
        return self.test_cases
    
    def get_tests_by_category(self, category: TestCategory) -> List[TestCase]:
        """Get tests by category"""
        return self.categories.get(category, [])
    
    def get_tests_by_difficulty(self, difficulty: Difficulty) -> List[TestCase]:
        """Get tests by difficulty"""
        return self.difficulties.get(difficulty, [])
    
    def get_random_tests(self, n: int = 10, category: Optional[TestCategory] = None,
                        difficulty: Optional[Difficulty] = None) -> List[TestCase]:
        """Get random selection of tests"""
        pool = self.test_cases
        
        if category:
            pool = [t for t in pool if t.category == category]
        
        if difficulty:
            pool = [t for t in pool if t.difficulty == difficulty]
        
        n = min(n, len(pool))
        return random.sample(pool, n) if pool else []
    
    def get_test_by_id(self, test_id: str) -> Optional[TestCase]:
        """Get specific test by ID"""
        for test in self.test_cases:
            if test.id == test_id:
                return test
        return None
    
    def get_spatial_tests(self) -> List[TestCase]:
        """Get only tests that require spatial reasoning"""
        return [t for t in self.test_cases if t.requires_spatial_reasoning]
    
    def get_logical_tests(self) -> List[TestCase]:
        """Get only pure logical tests"""
        return [t for t in self.test_cases if not t.requires_spatial_reasoning]
    
    def get_statistics(self) -> Dict:
        """Get statistics about the test suite"""
        stats = {
            'total_tests': len(self.test_cases),
            'categories': {},
            'difficulties': {},
            'languages': {},
            'spatial_tests': len(self.get_spatial_tests()),
            'logical_tests': len(self.get_logical_tests())
        }
        
        # Count by category
        for category in TestCategory:
            tests = self.get_tests_by_category(category)
            stats['categories'][category.value] = len(tests)
        
        # Count by difficulty
        for difficulty in Difficulty:
            tests = self.get_tests_by_difficulty(difficulty)
            stats['difficulties'][difficulty.value] = len(tests)
        
        # Count by language
        languages: Dict[str, int] = {}
        for test in self.test_cases:
            lang = test.language
            languages[lang] = languages.get(lang, 0) + 1
        stats['languages'] = languages
        
        return stats


def create_custom_test(
    question: str,
    answer: str,
    category: str = "logical_deduction",
    difficulty: str = "medium",
    language: str = "en",
    answer_variants: Optional[List[str]] = None,
    explanation: str = "",
    requires_spatial: bool = False,
    max_tokens: int = 100
) -> TestCase:
    """Helper function to create custom test cases"""
    
    return TestCase(
        id=f"custom_{random.randint(1000, 9999)}",
        category=TestCategory(category),
        difficulty=Difficulty(difficulty),
        language=language,
        question=question,
        answer=answer,
        answer_variants=answer_variants or [],
        explanation=explanation,
        requires_spatial_reasoning=requires_spatial,
        max_tokens=max_tokens
    )


def load_custom_tests_yaml(yaml_file: str) -> List[TestCase]:
    """Load custom tests from YAML file"""
    with open(yaml_file, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    
    tests = []
    for test_data in data.get('tests', []):
        try:
            test = TestCase(**test_data)
            tests.append(test)
        except Exception as e:
            print(f"Error loading custom test: {e}")
    
    return tests


if __name__ == "__main__":
    # Test the module
    suite = TestSuite()
    
    print("Test Suite Statistics:")
    print("-" * 40)
    stats = suite.get_statistics()
    for key, value in stats.items():
        if isinstance(value, dict):
            print(f"{key}:")
            for k, v in value.items():
                print(f"  {k}: {v}")
        else:
            print(f"{key}: {value}")
    
    # Test a random case
    print("\n" + "="*40)
    print("Sample Test Case:")
    print("-" * 40)
    
    tests = suite.get_random_tests(1)
    if tests:
        test = tests[0]
        print(f"ID: {test.id}")
        print(f"Category: {test.category.value}")
        print(f"Difficulty: {test.difficulty.value}")
        print(f"Question: {test.question}")
        print(f"Answer: {test.answer}")
        print(f"\nPrompt for LLM:")
        print(test.get_prompt())
        
        # Test evaluation
        print("\n" + "="*40)
        print("Testing evaluation:")
        test_responses = [
            test.answer,
            f"The answer is {test.answer}",
            "I don't know",
            test.answer_variants[0] if test.answer_variants else "wrong"
        ]
        
        for response in test_responses:
            is_correct = test.evaluate_response(response)
            confidence = test.get_confidence_score(response)
            print(f"Response: '{response[:50]}...' -> Correct: {is_correct}, Confidence: {confidence:.2f}")