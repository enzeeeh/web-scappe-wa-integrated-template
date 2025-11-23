"""
Generic Filter Engine

A flexible filter matching system that can handle various types of data filtering.
Supports exact match, range matching, list matching, and more complex conditions.
"""

import logging
import re
from typing import List, Dict, Any, Union, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from models import FilterCondition, FilterRule, FilterOperator
from database import GenericItem, UserFilter
from crud import MatchLogCRUD

logger = logging.getLogger(__name__)


class FilterEngine:
    """
    Main filter engine for matching items against user-defined filters
    """
    
    def __init__(self):
        self.operators = {
            FilterOperator.EQUALS: self._equals,
            FilterOperator.GREATER_THAN: self._greater_than,
            FilterOperator.LESS_THAN: self._less_than,
            FilterOperator.GREATER_EQUAL: self._greater_equal,
            FilterOperator.LESS_EQUAL: self._less_equal,
            FilterOperator.IN_LIST: self._in_list,
            FilterOperator.CONTAINS: self._contains,
            FilterOperator.REGEX: self._regex,
            FilterOperator.RANGE: self._range
        }
    
    def match_item_against_filter(self, item: GenericItem, filter_condition: FilterCondition) -> bool:
        """
        Check if an item matches a filter condition
        
        Args:
            item: The item to check
            filter_condition: The filter condition to match against
            
        Returns:
            True if the item matches the filter, False otherwise
        """
        if not filter_condition.rules:
            return False
        
        rule_results = []
        
        for rule in filter_condition.rules:
            try:
                result = self._evaluate_rule(item, rule)
                rule_results.append(result)
                logger.debug(f"Rule {rule.field} {rule.operator.value} {rule.value}: {result}")
            except Exception as e:
                logger.error(f"Error evaluating rule {rule.field}: {e}")
                rule_results.append(False)
        
        # Apply logic operator
        if filter_condition.logic.upper() == "OR":
            return any(rule_results)
        else:  # Default to AND
            return all(rule_results)
    
    def find_matching_items(self, db: Session, filter_condition: FilterCondition, limit: int = 100) -> List[GenericItem]:
        """
        Find all items that match a filter condition
        
        Args:
            db: Database session
            filter_condition: Filter condition to match
            limit: Maximum number of items to return
            
        Returns:
            List of matching items
        """
        # Get recent items (optimize by limiting the search scope)
        items = db.query(GenericItem).order_by(GenericItem.timestamp.desc()).limit(limit * 2).all()
        
        matching_items = []
        
        for item in items:
            if self.match_item_against_filter(item, filter_condition):
                matching_items.append(item)
                if len(matching_items) >= limit:
                    break
        
        return matching_items
    
    def process_new_items(self, db: Session, new_items: List[GenericItem]) -> Dict[str, Any]:
        """
        Process new items against all active filters and create matches
        
        Args:
            db: Database session
            new_items: List of new items to process
            
        Returns:
            Dictionary with processing results
        """
        if not new_items:
            return {"processed_items": 0, "total_matches": 0, "filters_processed": 0}
        
        # Get all active filters
        active_filters = db.query(UserFilter).filter(UserFilter.is_active == True).all()
        
        total_matches = 0
        processed_filters = 0
        
        for db_filter in active_filters:
            try:
                # Parse filter condition
                filter_condition = FilterCondition(**db_filter.filter_json)
                
                # Check each new item against this filter
                for item in new_items:
                    if self.match_item_against_filter(item, filter_condition):
                        # Check for duplicate matches
                        if not MatchLogCRUD.check_duplicate_match(db, db_filter.id, item.id):
                            # Create match log entry
                            MatchLogCRUD.create_match(db, db_filter.id, item.id)
                            total_matches += 1
                            logger.info(f"Match found: Filter {db_filter.id} -> Item {item.id}")
                
                processed_filters += 1
                
            except Exception as e:
                logger.error(f"Error processing filter {db_filter.id}: {e}")
        
        return {
            "processed_items": len(new_items),
            "total_matches": total_matches,
            "filters_processed": processed_filters
        }
    
    def _evaluate_rule(self, item: GenericItem, rule: FilterRule) -> bool:
        """Evaluate a single filter rule against an item"""
        # Get the field value from the item
        field_value = self._get_field_value(item, rule.field)
        
        if field_value is None and rule.operator != FilterOperator.EQUALS:
            return False
        
        # Get the appropriate operator function
        operator_func = self.operators.get(rule.operator)
        if not operator_func:
            logger.warning(f"Unknown operator: {rule.operator}")
            return False
        
        return operator_func(field_value, rule.value, rule.case_sensitive)
    
    def _get_field_value(self, item: GenericItem, field_name: str) -> Any:
        """Get field value from item, supporting nested fields and raw_data"""
        # Direct field access
        if hasattr(item, field_name):
            return getattr(item, field_name)
        
        # Check in raw_data
        if item.raw_data and field_name in item.raw_data:
            return item.raw_data[field_name]
        
        # Support nested field access (e.g., "raw_data.price")
        if "." in field_name:
            parts = field_name.split(".")
            value = item
            
            for part in parts:
                if hasattr(value, part):
                    value = getattr(value, part)
                elif isinstance(value, dict) and part in value:
                    value = value[part]
                else:
                    return None
            
            return value
        
        return None
    
    # Operator implementations
    def _equals(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Exact match comparison"""
        if field_value is None and filter_value is None:
            return True
        
        if field_value is None or filter_value is None:
            return False
        
        if isinstance(field_value, str) and isinstance(filter_value, str):
            if not case_sensitive:
                return field_value.lower() == filter_value.lower()
            return field_value == filter_value
        
        return field_value == filter_value
    
    def _greater_than(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Greater than comparison"""
        try:
            return float(field_value) > float(filter_value)
        except (ValueError, TypeError):
            return False
    
    def _less_than(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Less than comparison"""
        try:
            return float(field_value) < float(filter_value)
        except (ValueError, TypeError):
            return False
    
    def _greater_equal(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Greater than or equal comparison"""
        try:
            return float(field_value) >= float(filter_value)
        except (ValueError, TypeError):
            return False
    
    def _less_equal(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Less than or equal comparison"""
        try:
            return float(field_value) <= float(filter_value)
        except (ValueError, TypeError):
            return False
    
    def _in_list(self, field_value: Any, filter_value: List[Any], case_sensitive: bool) -> bool:
        """Check if field value is in list"""
        if not isinstance(filter_value, list):
            return False
        
        if isinstance(field_value, str) and not case_sensitive:
            # Case insensitive string comparison
            field_lower = field_value.lower()
            return any(
                isinstance(item, str) and item.lower() == field_lower 
                for item in filter_value
            )
        
        return field_value in filter_value
    
    def _contains(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Check if field value contains substring"""
        if not isinstance(field_value, str) or not isinstance(filter_value, str):
            return False
        
        if not case_sensitive:
            return filter_value.lower() in field_value.lower()
        
        return filter_value in field_value
    
    def _regex(self, field_value: Any, filter_value: Any, case_sensitive: bool) -> bool:
        """Regular expression matching"""
        if not isinstance(field_value, str) or not isinstance(filter_value, str):
            return False
        
        try:
            flags = 0 if case_sensitive else re.IGNORECASE
            return bool(re.search(filter_value, field_value, flags))
        except re.error as e:
            logger.error(f"Invalid regex pattern '{filter_value}': {e}")
            return False
    
    def _range(self, field_value: Any, filter_value: List[Any], case_sensitive: bool) -> bool:
        """Check if field value is within range [min, max]"""
        if not isinstance(filter_value, list) or len(filter_value) != 2:
            return False
        
        try:
            value = float(field_value)
            min_val = float(filter_value[0])
            max_val = float(filter_value[1])
            return min_val <= value <= max_val
        except (ValueError, TypeError):
            return False


class FilterValidator:
    """
    Validator for filter conditions and rules
    """
    
    @staticmethod
    def validate_filter_condition(filter_condition: FilterCondition) -> List[str]:
        """
        Validate a filter condition and return list of errors
        
        Args:
            filter_condition: Filter condition to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        if not filter_condition.rules:
            errors.append("Filter must have at least one rule")
        
        if filter_condition.logic not in ["AND", "OR"]:
            errors.append("Logic must be 'AND' or 'OR'")
        
        for i, rule in enumerate(filter_condition.rules):
            rule_errors = FilterValidator.validate_filter_rule(rule)
            for error in rule_errors:
                errors.append(f"Rule {i + 1}: {error}")
        
        return errors
    
    @staticmethod
    def validate_filter_rule(rule: FilterRule) -> List[str]:
        """
        Validate a single filter rule
        
        Args:
            rule: Filter rule to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        if not rule.field:
            errors.append("Field name is required")
        
        if rule.operator == FilterOperator.RANGE:
            if not isinstance(rule.value, list) or len(rule.value) != 2:
                errors.append("Range operator requires exactly 2 values [min, max]")
            else:
                try:
                    float(rule.value[0])
                    float(rule.value[1])
                except (ValueError, TypeError):
                    errors.append("Range values must be numeric")
        
        if rule.operator == FilterOperator.IN_LIST:
            if not isinstance(rule.value, list):
                errors.append("'in' operator requires a list of values")
        
        if rule.operator in [
            FilterOperator.GREATER_THAN,
            FilterOperator.LESS_THAN,
            FilterOperator.GREATER_EQUAL,
            FilterOperator.LESS_EQUAL
        ]:
            try:
                float(rule.value)
            except (ValueError, TypeError):
                errors.append(f"Operator {rule.operator.value} requires a numeric value")
        
        return errors


# Global filter engine instance
filter_engine = FilterEngine()


def get_filter_engine() -> FilterEngine:
    """Get the global filter engine instance"""
    return filter_engine