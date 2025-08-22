"""
PowerShell Engine - Core runtime engine
Manages variables, scopes, modules, and execution context
"""

import os
import sys
import subprocess
import threading
import time
from pathlib import Path
from collections import defaultdict, OrderedDict
from powershell_objects import PSObject, PSVariable, PSModule
from powershell_exceptions import PowerShellException

class PowerShellScope:
    """Represents a PowerShell execution scope"""
    
    def __init__(self, parent=None):
        self.parent = parent
        self.variables = {}
        self.functions = {}
        self.aliases = {}
        
    def get_variable(self, name):
        """Get variable from this scope or parent scopes"""
        if name in self.variables:
            return self.variables[name]
        elif self.parent:
            return self.parent.get_variable(name)
        return None
        
    def set_variable(self, name, value, scope='local'):
        """Set variable in appropriate scope"""
        if scope.lower() == 'global' and self.parent:
            # Find global scope
            current = self
            while current.parent:
                current = current.parent
            current.variables[name] = value
        else:
            self.variables[name] = value

class PowerShellEngine:
    """Core PowerShell engine managing execution environment"""
    
    def __init__(self):
        self.global_scope = PowerShellScope()
        self.current_scope = self.global_scope
        self.scope_stack = [self.global_scope]
        
        self.modules = {}
        self.loaded_modules = {}
        self.cmdlets = {}
        self.aliases = {}
        self.functions = {}
        
        self.execution_policy = 'RemoteSigned'
        self.error_action_preference = 'Continue'
        self.warning_preference = 'Continue'
        self.verbose_preference = 'SilentlyContinue'
        self.debug_preference = 'SilentlyContinue'
        
        self.current_location = Path.cwd()
        self.location_stack = []
        
        self.last_exit_code = 0
        self.error_record = None
        
        self._initialize_built_in_variables()
        self._initialize_automatic_variables()
        self._initialize_built_in_aliases()
        
    def _initialize_built_in_variables(self):
        """Initialize PowerShell built-in variables"""
        self.set_variable('$true', True)
        self.set_variable('$false', False)
        self.set_variable('$null', None)
        self.set_variable('$PWD', PSObject({'Path': str(self.current_location)}))
        self.set_variable('$HOME', str(Path.home()))
        self.set_variable('$PROFILE', str(Path.home() / 'Documents' / 'PowerShell' / 'Microsoft.PowerShell_profile.ps1'))
        self.set_variable('$PSHOME', os.path.dirname(os.path.abspath(__file__)))
        self.set_variable('$PID', os.getpid())
        self.set_variable('$HOST', PSObject({
            'Name': 'ConsoleHost',
            'Version': '7.4.0',
            'UI': PSObject({
                'RawUI': PSObject({
                    'WindowTitle': 'PowerShell'
                })
            })
        }))
        self.set_variable('$ExecutionContext', PSObject({
            'SessionState': PSObject({
                'Module': None,
                'Path': PSObject({'CurrentLocation': str(self.current_location)})
            })
        }))
        
    def _initialize_automatic_variables(self):
        """Initialize PowerShell automatic variables"""
        self.set_variable('$?', True)  # Success of last command
        self.set_variable('$^', '')    # First token of last command
        self.set_variable('$$', '')    # Last token of last command
        self.set_variable('$LASTEXITCODE', 0)
        self.set_variable('$ERROR', [])
        self.set_variable('$MATCHES', {})
        self.set_variable('$PSVERSION', PSObject({
            'Major': 7,
            'Minor': 4,
            'Build': 0,
            'Revision': 0,
            'PSVersion': '7.4.0'
        }))
        
        # Environment variables as $env:
        env_vars = PSObject()
        for key, value in os.environ.items():
            setattr(env_vars, key, value)
        self.set_variable('$env', env_vars)
        
    def _initialize_built_in_aliases(self):
        """Initialize PowerShell built-in aliases"""
        self.aliases.update({
            # Directory operations
            'cd': 'Set-Location',
            'chdir': 'Set-Location',
            'sl': 'Set-Location',
            'pwd': 'Get-Location',
            'gl': 'Get-Location',
            'ls': 'Get-ChildItem',
            'dir': 'Get-ChildItem',
            'gci': 'Get-ChildItem',
            'mkdir': 'New-Item',
            'md': 'New-Item',
            'ni': 'New-Item',
            'del': 'Remove-Item',
            'rm': 'Remove-Item',
            'ri': 'Remove-Item',
            'copy': 'Copy-Item',
            'cp': 'Copy-Item',
            'ci': 'Copy-Item',
            'move': 'Move-Item',
            'mv': 'Move-Item',
            'mi': 'Move-Item',
            'ren': 'Rename-Item',
            'rni': 'Rename-Item',
            
            # Process operations
            'ps': 'Get-Process',
            'gps': 'Get-Process',
            'kill': 'Stop-Process',
            'spps': 'Stop-Process',
            
            # Service operations
            'gsv': 'Get-Service',
            'sasv': 'Start-Service',
            'spsv': 'Stop-Service',
            
            # Content operations
            'cat': 'Get-Content',
            'gc': 'Get-Content',
            'type': 'Get-Content',
            'sc': 'Set-Content',
            'ac': 'Add-Content',
            
            # Object operations
            'select': 'Select-Object',
            'where': 'Where-Object',
            'foreach': 'ForEach-Object',
            'sort': 'Sort-Object',
            'group': 'Group-Object',
            'measure': 'Measure-Object',
            'compare': 'Compare-Object',
            'tee': 'Tee-Object',
            
            # Format operations
            'ft': 'Format-Table',
            'fl': 'Format-List',
            'fw': 'Format-Wide',
            'fc': 'Format-Custom',
            
            # Output operations
            'echo': 'Write-Output',
            'write': 'Write-Output',
            'out': 'Out-Default',
            
            # Variable operations
            'set': 'Set-Variable',
            'sv': 'Set-Variable',
            'gv': 'Get-Variable',
            
            # History operations
            'h': 'Get-History',
            'history': 'Get-History',
            'r': 'Invoke-History',
            
            # Help operations
            'man': 'Get-Help',
            'help': 'Get-Help',
            
            # Module operations
            'ipmo': 'Import-Module',
            'gmo': 'Get-Module',
            'rmo': 'Remove-Module',
            
            # Common shortcuts
            'cls': 'Clear-Host',
            'clear': 'Clear-Host',
            'exit': 'Exit-PSSession',
            'quit': 'Exit-PSSession'
        })
        
    def push_scope(self):
        """Create and push new scope"""
        new_scope = PowerShellScope(self.current_scope)
        self.scope_stack.append(new_scope)
        self.current_scope = new_scope
        
    def pop_scope(self):
        """Pop current scope and return to parent"""
        if len(self.scope_stack) > 1:
            self.scope_stack.pop()
            self.current_scope = self.scope_stack[-1]
            
    def get_variable(self, name):
        """Get variable value"""
        # Handle special variable formats
        if name.startswith('$'):
            name = name[1:]
            
        # Handle array indexing
        if '[' in name and name.endswith(']'):
            var_name = name.split('[')[0]
            index_part = name[name.find('['):name.rfind(']')+1]
            try:
                index = eval(index_part[1:-1])  # Remove brackets and evaluate
                var_value = self.current_scope.get_variable(var_name)
                if var_value is not None and hasattr(var_value, '__getitem__'):
                    return var_value[index]
            except:
                pass
                
        return self.current_scope.get_variable(name)
        
    def set_variable(self, name, value, scope='local'):
        """Set variable value"""
        if name.startswith('$'):
            name = name[1:]
            
        self.current_scope.set_variable(name, value, scope)
        
        # Update automatic variables
        if name not in ['?', '^', '$$', 'LASTEXITCODE', 'ERROR']:
            self.set_variable('$?', True)
            
    def get_location(self):
        """Get current location"""
        return str(self.current_location)
        
    def set_location(self, path):
        """Set current location"""
        try:
            new_path = Path(path).resolve()
            if new_path.exists():
                self.current_location = new_path
                os.chdir(str(new_path))
                self.set_variable('$PWD', PSObject({'Path': str(new_path)}))
                return True
            else:
                raise PowerShellException(f"Cannot find path '{path}' because it does not exist.")
        except Exception as e:
            raise PowerShellException(f"Set-Location: {str(e)}")
            
    def push_location(self, path=None):
        """Push current location onto stack and optionally change to new path"""
        self.location_stack.append(self.current_location)
        if path:
            self.set_location(path)
            
    def pop_location(self):
        """Pop location from stack and change to it"""
        if self.location_stack:
            location = self.location_stack.pop()
            self.set_location(str(location))
        else:
            raise PowerShellException("Pop-Location: Cannot retrieve the location because the location stack is empty.")
            
    def resolve_alias(self, name):
        """Resolve alias to actual command name"""
        return self.aliases.get(name, name)
        
    def add_alias(self, name, value):
        """Add new alias"""
        self.aliases[name] = value
        
    def load_module(self, module_name):
        """Load PowerShell module"""
        if module_name in self.loaded_modules:
            return self.loaded_modules[module_name]
            
        # Create mock module for now
        module = PSModule(module_name)
        self.loaded_modules[module_name] = module
        return module
        
    def invoke_command(self, command, args=None):
        """Invoke external command"""
        try:
            if args is None:
                args = []
                
            # Convert command and args to strings
            cmd_parts = [str(command)]
            cmd_parts.extend([str(arg) for arg in args])
            
            # Execute command
            result = subprocess.run(
                cmd_parts,
                capture_output=True,
                text=True,
                cwd=str(self.current_location)
            )
            
            self.last_exit_code = result.returncode
            self.set_variable('$LASTEXITCODE', result.returncode)
            self.set_variable('$?', result.returncode == 0)
            
            if result.stdout:
                return result.stdout.strip().split('\n')
            elif result.returncode != 0 and result.stderr:
                raise PowerShellException(result.stderr.strip())
            else:
                return None
                
        except FileNotFoundError:
            raise PowerShellException(f"The term '{command}' is not recognized as the name of a cmdlet, function, script file, or operable program.")
        except Exception as e:
            raise PowerShellException(f"Command execution failed: {str(e)}")
            
    def write_error(self, message):
        """Write error message"""
        error_list = self.get_variable('ERROR') or []
        error_list.append(message)
        self.set_variable('$ERROR', error_list)
        
    def write_warning(self, message):
        """Write warning message"""
        if self.warning_preference != 'SilentlyContinue':
            print(f"WARNING: {message}", file=sys.stderr)
            
    def write_verbose(self, message):
        """Write verbose message"""
        if self.verbose_preference == 'Continue':
            print(f"VERBOSE: {message}")
            
    def write_debug(self, message):
        """Write debug message"""
        if self.debug_preference == 'Continue':
            print(f"DEBUG: {message}")