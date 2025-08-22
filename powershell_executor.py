"""
PowerShell Command Executor - Executes parsed PowerShell commands
Handles cmdlets, functions, aliases, and external programs
"""

import os
import sys
import subprocess
import re
import json
import shutil
from pathlib import Path
from typing import Any, List, Dict, Optional, Union

from powershell_engine import PowerShellEngine
from powershell_parser import ParsedCommand, ParsedPipeline
from powershell_objects import PSObject, FileInfo, DirectoryInfo, ProcessInfo, ServiceInfo, PSCustomObject, ErrorRecord
from powershell_exceptions import (
    PowerShellException, PowerShellCommandNotFoundException, PowerShellFileNotFoundException,
    PowerShellParameterException, PowerShellRuntimeException, PowerShellNotImplementedException
)
from powershell_cmdlets import PowerShellCmdlets

class PowerShellExecutor:
    """Executes PowerShell commands and pipelines"""
    
    def __init__(self, engine: PowerShellEngine):
        self.engine = engine
        self.cmdlets = PowerShellCmdlets(engine)
        self.pipeline_input = None
        
    def execute(self, command_or_pipeline) -> Any:
        """Execute command or pipeline"""
        if isinstance(command_or_pipeline, ParsedPipeline):
            return self.execute_pipeline(command_or_pipeline)
        elif isinstance(command_or_pipeline, ParsedCommand):
            return self.execute_command(command_or_pipeline)
        else:
            raise PowerShellRuntimeException("Invalid command or pipeline object")
            
    def execute_pipeline(self, pipeline: ParsedPipeline) -> Any:
        """Execute a pipeline of commands"""
        if not pipeline.commands:
            return None
            
        result = None
        
        for i, command in enumerate(pipeline.commands):
            # Set pipeline input for all commands except the first
            if i > 0:
                self.pipeline_input = result
            else:
                self.pipeline_input = None
                
            try:
                result = self.execute_command(command)
            except PowerShellException:
                raise
            except Exception as e:
                raise PowerShellRuntimeException(f"Pipeline execution error: {str(e)}")
                
        return result
        
    def execute_command(self, command: ParsedCommand) -> Any:
        """Execute a single command"""
        if command.is_assignment:
            return self._execute_assignment(command)
        elif command.is_expression:
            return self._execute_expression(command)
        else:
            return self._execute_cmdlet_or_function(command)
            
    def _execute_assignment(self, command: ParsedCommand) -> Any:
        """Execute variable assignment"""
        if len(command.arguments) >= 2:
            var_name = command.arguments[0]
            var_value = self._resolve_value(command.arguments[1])
            
            # Remove $ prefix if present
            if var_name.startswith('$'):
                var_name = var_name[1:]
                
            self.engine.set_variable(var_name, var_value)
            return var_value
        else:
            raise PowerShellParameterException("Invalid assignment syntax")
            
    def _execute_expression(self, command: ParsedCommand) -> Any:
        """Execute PowerShell expression"""
        if command.arguments:
            expression = command.arguments[0]
            return self._evaluate_expression(expression)
        else:
            raise PowerShellParameterException("No expression provided")
            
    def _execute_cmdlet_or_function(self, command: ParsedCommand) -> Any:
        """Execute cmdlet, function, or external command"""
        # Resolve aliases
        resolved_name = self.engine.resolve_alias(command.name)
        
        # Try built-in cmdlets first
        if hasattr(self.cmdlets, resolved_name.replace('-', '_')):
            cmdlet_method = getattr(self.cmdlets, resolved_name.replace('-', '_'))
            return self._invoke_cmdlet(cmdlet_method, command)
            
        # Try functions
        if resolved_name in self.engine.functions:
            return self._invoke_function(self.engine.functions[resolved_name], command)
            
        # Try external commands
        return self._invoke_external_command(resolved_name, command)
        
    def _invoke_cmdlet(self, cmdlet_method, command: ParsedCommand) -> Any:
        """Invoke built-in cmdlet"""
        try:
            # Prepare parameters
            kwargs = {}
            
            # Add named parameters
            for param_name, param_value in command.parameters.items():
                kwargs[param_name] = self._resolve_value(param_value)
                
            # Add positional arguments
            if command.arguments:
                resolved_args = [self._resolve_value(arg) for arg in command.arguments]
                kwargs['_positional_args'] = resolved_args
                
            # Add pipeline input
            if self.pipeline_input is not None:
                kwargs['_pipeline_input'] = self.pipeline_input
                
            return cmdlet_method(**kwargs)
            
        except TypeError as e:
            raise PowerShellParameterException(f"Parameter error in {command.name}: {str(e)}")
        except Exception as e:
            raise PowerShellRuntimeException(f"Error executing {command.name}: {str(e)}")
            
    def _invoke_function(self, function_def, command: ParsedCommand) -> Any:
        """Invoke user-defined function"""
        raise PowerShellNotImplementedException("User-defined functions")
        
    def _invoke_external_command(self, command_name: str, command: ParsedCommand) -> Any:
        """Invoke external command or program"""
        try:
            cmd_parts = [command_name]
            
            # Add parameters
            for param_name, param_value in command.parameters.items():
                if param_value is True:
                    cmd_parts.append(f"-{param_name}")
                else:
                    cmd_parts.extend([f"-{param_name}", str(param_value)])
                    
            # Add arguments
            for arg in command.arguments:
                cmd_parts.append(str(self._resolve_value(arg)))
                
            return self.engine.invoke_command(command_name, cmd_parts[1:])
            
        except Exception as e:
            raise PowerShellCommandNotFoundException(command_name)
            
    def _resolve_value(self, value: Any) -> Any:
        """Resolve variable references and expressions in values"""
        if isinstance(value, dict):
            if value.get('type') == 'variable':
                var_name = value['name']
                if var_name.startswith('$'):
                    var_name = var_name[1:]
                return self.engine.get_variable(var_name)
            elif value.get('type') == 'expression':
                return self._evaluate_expression(value['value'])
        elif isinstance(value, str):
            # Handle variable expansion in strings
            if '$' in value:
                return self._expand_variables(value)
        elif isinstance(value, list):
            # Resolve array elements
            return [self._resolve_value(item) for item in value]
            
        return value
        
    def _expand_variables(self, text: str) -> str:
        """Expand variables in string"""
        def replace_var(match):
            var_name = match.group(1)
            if var_name.startswith('{') and var_name.endswith('}'):
                var_name = var_name[1:-1]
            value = self.engine.get_variable(var_name)
            return str(value) if value is not None else f"${var_name}"
            
        # Pattern to match $varname or ${varname}
        pattern = r'\$([a-zA-Z_][a-zA-Z0-9_]*|\{[^}]+\})'
        return re.sub(pattern, replace_var, text)
        
    def _evaluate_expression(self, expression: str) -> Any:
        """Evaluate PowerShell expression"""
        # This is a simplified expression evaluator
        # A full implementation would need a proper expression parser
        
        expression = expression.strip()
        
        # Handle simple arithmetic
        try:
            # Replace PowerShell operators with Python equivalents
            expr = expression
            expr = re.sub(r'-eq\b', '==', expr)
            expr = re.sub(r'-ne\b', '!=', expr)
            expr = re.sub(r'-gt\b', '>', expr)
            expr = re.sub(r'-ge\b', '>=', expr)
            expr = re.sub(r'-lt\b', '<', expr)
            expr = re.sub(r'-le\b', '<=', expr)
            expr = re.sub(r'-and\b', ' and ', expr)
            expr = re.sub(r'-or\b', ' or ', expr)
            expr = re.sub(r'-not\b', ' not ', expr)
            
            # Expand variables
            expr = self._expand_variables(expr)
            
            # Try to evaluate as Python expression (limited for security)
            if re.match(r'^[0-9+\-*/().\s]+$', expr):
                return eval(expr)
            elif re.match(r'^["\'][^"\']*["\']$', expr):
                return expr[1:-1]  # String literal
            else:
                # Return as string if can't evaluate
                return expression
                
        except:
            return expression