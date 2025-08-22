"""
PowerShell Parser - Parses PowerShell syntax into executable commands
Handles complex PowerShell syntax including pipelines, variables, expressions, etc.
"""

import re
import ast
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum

from powershell_exceptions import PowerShellParseException

class TokenType(Enum):
    """PowerShell token types"""
    COMMAND = "command"
    PARAMETER = "parameter"
    ARGUMENT = "argument"
    VARIABLE = "variable"
    STRING = "string"
    NUMBER = "number"
    OPERATOR = "operator"
    PIPE = "pipe"
    SEMICOLON = "semicolon"
    NEWLINE = "newline"
    COMMENT = "comment"
    KEYWORD = "keyword"
    EXPRESSION = "expression"
    SCRIPTBLOCK = "scriptblock"

@dataclass
class Token:
    """Represents a parsed token"""
    type: TokenType
    value: str
    position: int
    line: int
    column: int

@dataclass
class ParsedCommand:
    """Represents a parsed PowerShell command"""
    name: str
    parameters: Dict[str, Any]
    arguments: List[Any]
    is_expression: bool = False
    is_assignment: bool = False
    assignment_target: str = None
    raw_text: str = ""

@dataclass
class ParsedPipeline:
    """Represents a parsed PowerShell pipeline"""
    commands: List[ParsedCommand]
    raw_text: str = ""

class PowerShellParser:
    """PowerShell command parser"""
    
    def __init__(self):
        self.keywords = {
            'if', 'else', 'elseif', 'switch', 'for', 'foreach', 'while', 'do',
            'function', 'filter', 'param', 'begin', 'process', 'end',
            'try', 'catch', 'finally', 'throw', 'trap',
            'return', 'break', 'continue', 'exit',
            'class', 'enum', 'using', 'namespace',
            'and', 'or', 'not', 'xor', 'band', 'bor', 'bnot', 'bxor',
            'eq', 'ne', 'gt', 'ge', 'lt', 'le', 'like', 'notlike',
            'match', 'notmatch', 'contains', 'notcontains',
            'in', 'notin', 'is', 'isnot', 'as'
        }
        
        self.operators = {
            '+', '-', '*', '/', '%', '=', '+=', '-=', '*=', '/=', '%=',
            '++', '--', '==', '!=', '>', '>=', '<', '<=',
            '-eq', '-ne', '-gt', '-ge', '-lt', '-le',
            '-like', '-notlike', '-match', '-notmatch',
            '-contains', '-notcontains', '-in', '-notin',
            '-is', '-isnot', '-as', '-and', '-or', '-not', '-xor',
            '-band', '-bor', '-bnot', '-bxor', '-shl', '-shr'
        }
        
    def parse(self, script_content: str) -> List[ParsedPipeline]:
        """Parse complete PowerShell script"""
        # Remove BOM if present
        if script_content.startswith('\ufeff'):
            script_content = script_content[1:]
            
        # Split into lines and statements
        statements = self._split_statements(script_content)
        pipelines = []
        
        for statement in statements:
            if statement.strip() and not statement.strip().startswith('#'):
                try:
                    pipeline = self.parse_pipeline(statement)
                    if pipeline:
                        pipelines.append(pipeline)
                except PowerShellParseException:
                    raise
                except Exception as e:
                    raise PowerShellParseException(f"Parse error: {str(e)}")
                    
        return pipelines
        
    def parse_single(self, command_line: str) -> ParsedPipeline:
        """Parse single command line"""
        return self.parse_pipeline(command_line)
        
    def parse_pipeline(self, pipeline_text: str) -> ParsedPipeline:
        """Parse a single pipeline"""
        pipeline_text = pipeline_text.strip()
        if not pipeline_text:
            return None
            
        # Split by pipe character (|) but respect quotes and parentheses
        command_parts = self._split_pipeline(pipeline_text)
        commands = []
        
        for part in command_parts:
            command = self.parse_command(part.strip())
            if command:
                commands.append(command)
                
        return ParsedPipeline(commands=commands, raw_text=pipeline_text)
        
    def parse_command(self, command_text: str) -> ParsedCommand:
        """Parse a single command"""
        command_text = command_text.strip()
        if not command_text:
            return None
            
        # Check if this is an assignment
        if '=' in command_text and not self._is_comparison(command_text):
            return self._parse_assignment(command_text)
            
        # Check if this is an expression
        if self._is_expression(command_text):
            return self._parse_expression(command_text)
            
        # Parse as regular command
        tokens = self._tokenize(command_text)
        if not tokens:
            return None
            
        # First token should be command name
        command_name = tokens[0].value
        parameters = {}
        arguments = []
        
        i = 1
        while i < len(tokens):
            token = tokens[i]
            
            if token.type == TokenType.PARAMETER:
                # Parameter with potential value
                param_name = token.value.lstrip('-')
                param_value = True  # Switch parameter by default
                
                # Check if next token is the value
                if i + 1 < len(tokens) and tokens[i + 1].type != TokenType.PARAMETER:
                    param_value = self._parse_value(tokens[i + 1].value)
                    i += 1
                    
                parameters[param_name] = param_value
                
            else:
                # Regular argument
                arguments.append(self._parse_value(token.value))
                
            i += 1
            
        return ParsedCommand(
            name=command_name,
            parameters=parameters,
            arguments=arguments,
            raw_text=command_text
        )
        
    def _split_statements(self, content: str) -> List[str]:
        """Split content into individual statements"""
        statements = []
        current_statement = ""
        in_string = False
        string_char = None
        paren_depth = 0
        brace_depth = 0
        i = 0
        
        while i < len(content):
            char = content[i]
            
            # Handle string literals
            if char in ['"', "'"] and (i == 0 or content[i-1] != '`'):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
                    
            # Handle parentheses and braces
            elif not in_string:
                if char == '(':
                    paren_depth += 1
                elif char == ')':
                    paren_depth -= 1
                elif char == '{':
                    brace_depth += 1
                elif char == '}':
                    brace_depth -= 1
                elif char == ';' and paren_depth == 0 and brace_depth == 0:
                    # Statement separator
                    if current_statement.strip():
                        statements.append(current_statement.strip())
                    current_statement = ""
                    i += 1
                    continue
                elif char == '\n' and paren_depth == 0 and brace_depth == 0:
                    # End of statement on newline
                    if current_statement.strip():
                        statements.append(current_statement.strip())
                    current_statement = ""
                    i += 1
                    continue
                    
            current_statement += char
            i += 1
            
        # Add final statement
        if current_statement.strip():
            statements.append(current_statement.strip())
            
        return statements
        
    def _split_pipeline(self, pipeline_text: str) -> List[str]:
        """Split pipeline by pipe character"""
        parts = []
        current_part = ""
        in_string = False
        string_char = None
        paren_depth = 0
        i = 0
        
        while i < len(pipeline_text):
            char = pipeline_text[i]
            
            if char in ['"', "'"] and (i == 0 or pipeline_text[i-1] != '`'):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
                    
            elif not in_string:
                if char == '(':
                    paren_depth += 1
                elif char == ')':
                    paren_depth -= 1
                elif char == '|' and paren_depth == 0:
                    # Pipeline separator
                    if current_part.strip():
                        parts.append(current_part.strip())
                    current_part = ""
                    i += 1
                    continue
                    
            current_part += char
            i += 1
            
        if current_part.strip():
            parts.append(current_part.strip())
            
        return parts
        
    def _tokenize(self, text: str) -> List[Token]:
        """Tokenize command text"""
        tokens = []
        i = 0
        line = 1
        column = 1
        
        while i < len(text):
            # Skip whitespace
            if text[i].isspace():
                if text[i] == '\n':
                    line += 1
                    column = 1
                else:
                    column += 1
                i += 1
                continue
                
            start_pos = i
            start_column = column
            
            # String literals
            if text[i] in ['"', "'"]:
                quote_char = text[i]
                value = ""
                i += 1
                column += 1
                
                while i < len(text) and text[i] != quote_char:
                    if text[i] == '`' and i + 1 < len(text):
                        # Escape sequence
                        i += 1
                        column += 1
                        if text[i] == 'n':
                            value += '\n'
                        elif text[i] == 't':
                            value += '\t'
                        elif text[i] == 'r':
                            value += '\r'
                        elif text[i] == '`':
                            value += '`'
                        elif text[i] == quote_char:
                            value += quote_char
                        else:
                            value += text[i]
                    else:
                        value += text[i]
                    i += 1
                    column += 1
                    
                if i < len(text):
                    i += 1  # Skip closing quote
                    column += 1
                    
                tokens.append(Token(TokenType.STRING, value, start_pos, line, start_column))
                
            # Numbers
            elif text[i].isdigit() or (text[i] == '.' and i + 1 < len(text) and text[i + 1].isdigit()):
                value = ""
                while i < len(text) and (text[i].isdigit() or text[i] == '.'):
                    value += text[i]
                    i += 1
                    column += 1
                    
                tokens.append(Token(TokenType.NUMBER, value, start_pos, line, start_column))
                
            # Variables
            elif text[i] == ':': 
                value = "$"
                i += 1
                column += 1
                
                # Variable name
                while i < len(text) and (text[i].isalnum() or text[i] in ['_', ':', '?', '^']):
                    value += text[i]
                    i += 1
                    column += 1
                    
                # Handle array indexing
                if i < len(text) and text[i] == '[':
                    bracket_count = 1
                    value += text[i]
                    i += 1
                    column += 1
                    
                    while i < len(text) and bracket_count > 0:
                        if text[i] == '[':
                            bracket_count += 1
                        elif text[i] == ']':
                            bracket_count -= 1
                        value += text[i]
                        i += 1
                        column += 1
                        
                tokens.append(Token(TokenType.VARIABLE, value, start_pos, line, start_column))
                
            # Parameters (starting with -)
            elif text[i] == '-' and i + 1 < len(text) and text[i + 1].isalpha():
                value = ""
                while i < len(text) and (text[i].isalnum() or text[i] in ['-', '_']):
                    value += text[i]
                    i += 1
                    column += 1
                    
                tokens.append(Token(TokenType.PARAMETER, value, start_pos, line, start_column))
                
            # Operators
            elif text[i:i+2] in self.operators:
                value = text[i:i+2]
                tokens.append(Token(TokenType.OPERATOR, value, start_pos, line, start_column))
                i += 2
                column += 2
                
            elif text[i] in self.operators:
                value = text[i]
                tokens.append(Token(TokenType.OPERATOR, value, start_pos, line, start_column))
                i += 1
                column += 1
                
            # Pipe
            elif text[i] == '|':
                tokens.append(Token(TokenType.PIPE, '|', start_pos, line, start_column))
                i += 1
                column += 1
                
            # Comments
            elif text[i] == '#':
                value = ""
                while i < len(text) and text[i] != '\n':
                    value += text[i]
                    i += 1
                    column += 1
                tokens.append(Token(TokenType.COMMENT, value, start_pos, line, start_column))
                
            # Script blocks
            elif text[i] == '{':
                brace_count = 1
                value = "{"
                i += 1
                column += 1
                
                while i < len(text) and brace_count > 0:
                    if text[i] == '{':
                        brace_count += 1
                    elif text[i] == '}':
                        brace_count -= 1
                    elif text[i] == '\n':
                        line += 1
                        column = 1
                    else:
                        column += 1
                    value += text[i]
                    i += 1
                    
                tokens.append(Token(TokenType.SCRIPTBLOCK, value, start_pos, line, start_column))
                
            # Regular words/commands
            else:
                value = ""
                while i < len(text) and not text[i].isspace() and text[i] not in ['|', ';', '(', ')', '{', '}', '[', ']']:
                    value += text[i]
                    i += 1
                    column += 1
                    
                if value:
                    if value.lower() in self.keywords:
                        tokens.append(Token(TokenType.KEYWORD, value, start_pos, line, start_column))
                    else:
                        tokens.append(Token(TokenType.COMMAND, value, start_pos, line, start_column))
                        
        return tokens
        
    def _parse_assignment(self, command_text: str) -> ParsedCommand:
        """Parse variable assignment"""
        # Find assignment operator
        assignment_ops = ['=', '+=', '-=', '*=', '/=', '%=']
        op = None
        op_pos = -1
        
        for assign_op in assignment_ops:
            pos = command_text.find(assign_op)
            if pos != -1 and (op_pos == -1 or pos < op_pos):
                op = assign_op
                op_pos = pos
                
        if op_pos == -1:
            raise PowerShellParseException("Invalid assignment syntax")
            
        target = command_text[:op_pos].strip()
        value_text = command_text[op_pos + len(op):].strip()
        
        # Parse the value
        if value_text.startswith('(') and value_text.endswith(')'):
            # Expression in parentheses
            value = self._parse_expression_value(value_text[1:-1])
        else:
            value = self._parse_value(value_text)
            
        return ParsedCommand(
            name="Set-Variable",
            parameters={},
            arguments=[target, value],
            is_assignment=True,
            assignment_target=target,
            raw_text=command_text
        )
        
    def _parse_expression(self, command_text: str) -> ParsedCommand:
        """Parse PowerShell expression"""
        return ParsedCommand(
            name="Invoke-Expression",
            parameters={},
            arguments=[command_text],
            is_expression=True,
            raw_text=command_text
        )
        
    def _parse_value(self, value_text: str) -> Any:
        """Parse a value (string, number, variable, etc.)"""
        value_text = value_text.strip()
        
        if not value_text:
            return ""
            
        # Variable reference
        if value_text.startswith('$'):
            return {'type': 'variable', 'name': value_text}
            
        # String literal (already processed in tokenizer)
        if (value_text.startswith('"') and value_text.endswith('"')) or \
           (value_text.startswith("'") and value_text.endswith("'")):
            return value_text[1:-1]  # Remove quotes
            
        # Number
        try:
            if '.' in value_text:
                return float(value_text)
            else:
                return int(value_text)
        except ValueError:
            pass
            
        # Boolean
        if value_text.lower() == '$true':
            return True
        elif value_text.lower() == '$false':
            return False
        elif value_text.lower() == '$null':
            return None
            
        # Array
        if value_text.startswith('(') and value_text.endswith(')'):
            # Parse as array or expression
            inner = value_text[1:-1].strip()
            if ',' in inner:
                # Array
                items = [self._parse_value(item.strip()) for item in inner.split(',')]
                return items
            else:
                # Single expression in parentheses
                return self._parse_value(inner)
                
        # Hash table
        if value_text.startswith('@{') and value_text.endswith('}'):
            # Parse hash table
            inner = value_text[2:-1].strip()
            result = {}
            if inner:
                pairs = self._split_hash_pairs(inner)
                for pair in pairs:
                    if '=' in pair:
                        key, val = pair.split('=', 1)
                        result[key.strip()] = self._parse_value(val.strip())
            return result
            
        # Default: return as string
        return value_text
        
    def _parse_expression_value(self, expr_text: str) -> Any:
        """Parse expression value"""
        # This would need full expression parsing
        # For now, return as expression object
        return {'type': 'expression', 'value': expr_text}
        
    def _split_hash_pairs(self, hash_content: str) -> List[str]:
        """Split hash table content into key-value pairs"""
        pairs = []
        current_pair = ""
        paren_depth = 0
        in_string = False
        string_char = None
        
        for char in hash_content:
            if char in ['"', "'"] and not in_string:
                in_string = True
                string_char = char
            elif char == string_char and in_string:
                in_string = False
                string_char = None
            elif not in_string:
                if char == '(':
                    paren_depth += 1
                elif char == ')':
                    paren_depth -= 1
                elif char == ';' and paren_depth == 0:
                    if current_pair.strip():
                        pairs.append(current_pair.strip())
                    current_pair = ""
                    continue
                    
            current_pair += char
            
        if current_pair.strip():
            pairs.append(current_pair.strip())
            
        return pairs
        
    def _is_comparison(self, text: str) -> bool:
        """Check if text contains comparison operator"""
        comparison_ops = ['-eq', '-ne', '-gt', '-ge', '-lt', '-le', '-like', '-notlike',
                         '-match', '-notmatch', '-contains', '-notcontains', '==', '!=',
                         '>', '>=', '<', '<=']
        
        for op in comparison_ops:
            if op in text:
                return True
        return False
        
    def _is_expression(self, text: str) -> bool:
        """Check if text is an expression rather than a command"""
        # Simple heuristic: if it starts with a number, variable, or parenthesis
        # or contains arithmetic operators, treat as expression
        text = text.strip()
        
        if not text:
            return False
            
        # Starts with number, variable, or parenthesis
        if text[0].isdigit() or text.startswith(')') or text.startswith('('):
            return True
            
        # Contains arithmetic operators
        arithmetic_ops = ['+', '-', '*', '/', '%', '++', '--']
        for op in arithmetic_ops:
            if op in text and not text.startswith('-'):  # Ignore parameters
                return True
                
        # Contains comparison operators
        if self._is_comparison(text):
            return True
            
        return False