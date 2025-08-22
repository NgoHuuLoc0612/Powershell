"""
PowerShell Objects - Core object system
Implements PSObject, PSVariable, PSModule and other PowerShell object types
"""

import sys
import os
import json
import datetime
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
from collections import OrderedDict

class PSObject:
    """PowerShell object wrapper - equivalent to PSObject in PowerShell"""
    
    def __init__(self, base_object=None, **properties):
        self._base_object = base_object if base_object is not None else {}
        self._properties = {}
        self._methods = {}
        self._type_names = []
        
        # Add properties from kwargs
        for key, value in properties.items():
            self._properties[key] = value
            
        # Add properties from base object if it's a dict
        if isinstance(base_object, dict):
            for key, value in base_object.items():
                self._properties[key] = value
                
        # Set default type names
        if base_object is not None:
            self._type_names.append(type(base_object).__name__)
        self._type_names.extend(['PSObject', 'Object'])
        
    def __getattr__(self, name):
        """Get property value"""
        if name.startswith('_'):
            return object.__getattribute__(self, name)
            
        if name in self._properties:
            return self._properties[name]
        elif hasattr(self._base_object, name):
            return getattr(self._base_object, name)
        else:
            raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
            
    def __setattr__(self, name, value):
        """Set property value"""
        if name.startswith('_'):
            object.__setattr__(self, name, value)
        else:
            self._properties[name] = value
            
    def __getitem__(self, key):
        """Dictionary-style access"""
        if key in self._properties:
            return self._properties[key]
        elif isinstance(self._base_object, dict) and key in self._base_object:
            return self._base_object[key]
        else:
            raise KeyError(key)
            
    def __setitem__(self, key, value):
        """Dictionary-style assignment"""
        self._properties[key] = value
        
    def __contains__(self, key):
        """Check if property exists"""
        return key in self._properties or (isinstance(self._base_object, dict) and key in self._base_object)
        
    def __str__(self):
        """String representation"""
        if self._base_object is not None and not isinstance(self._base_object, dict):
            return str(self._base_object)
        elif self._properties:
            return self.to_string()
        else:
            return "PSObject"
            
    def __repr__(self):
        """Debug representation"""
        return f"PSObject({self._properties})"
        
    def to_string(self):
        """Format object as PowerShell would display it"""
        if not self._properties:
            return str(self._base_object) if self._base_object is not None else ""
            
        # Format as property list for objects with multiple properties
        if len(self._properties) > 1:
            lines = []
            for key, value in self._properties.items():
                if isinstance(value, (list, tuple)):
                    value_str = f"[{', '.join(str(v) for v in value)}]"
                elif isinstance(value, dict):
                    value_str = f"@{{{', '.join(f'{k}={v}' for k, v in value.items())}}}"
                else:
                    value_str = str(value)
                lines.append(f"{key} : {value_str}")
            return "\n".join(lines)
        else:
            # Single property - just return the value
            return str(next(iter(self._properties.values())))
            
    def get_properties(self):
        """Get all properties"""
        result = {}
        if isinstance(self._base_object, dict):
            result.update(self._base_object)
        result.update(self._properties)
        return result
        
    def get_type_names(self):
        """Get PowerShell type names"""
        return self._type_names.copy()
        
    def add_member(self, name, value, member_type='Property'):
        """Add a member to the object"""
        if member_type == 'Property':
            self._properties[name] = value
        elif member_type == 'Method':
            self._methods[name] = value

class PSVariable:
    """PowerShell variable object"""
    
    def __init__(self, name, value=None, description="", options=None):
        self.name = name
        self.value = value
        self.description = description
        self.options = options or []
        self.attributes = []
        
    def __str__(self):
        return str(self.value)
        
    def __repr__(self):
        return f"PSVariable(name='{self.name}', value={repr(self.value)})"

class PSModule:
    """PowerShell module object"""
    
    def __init__(self, name, path=None):
        self.name = name
        self.path = path
        self.version = "1.0.0"
        self.author = ""
        self.description = ""
        self.cmdlets = {}
        self.functions = {}
        self.variables = {}
        self.aliases = {}
        self.exported_cmdlets = []
        self.exported_functions = []
        self.exported_variables = []
        self.exported_aliases = []
        
    def __str__(self):
        return self.name
        
    def __repr__(self):
        return f"PSModule(name='{self.name}', path='{self.path}')"

class FileInfo(PSObject):
    """Represents file information similar to PowerShell's FileInfo"""
    
    def __init__(self, path):
        self.path = Path(path)
        stat = self.path.stat() if self.path.exists() else None
        
        properties = {
            'Name': self.path.name,
            'FullName': str(self.path.absolute()),
            'DirectoryName': str(self.path.parent),
            'Directory': DirectoryInfo(self.path.parent),
            'Extension': self.path.suffix,
            'Exists': self.path.exists(),
            'CreationTime': datetime.datetime.fromtimestamp(stat.st_ctime) if stat else None,
            'LastWriteTime': datetime.datetime.fromtimestamp(stat.st_mtime) if stat else None,
            'LastAccessTime': datetime.datetime.fromtimestamp(stat.st_atime) if stat else None,
            'Length': stat.st_size if stat and self.path.is_file() else 0,
            'Mode': self._get_mode_string(),
            'Attributes': self._get_attributes(),
            'IsReadOnly': not os.access(self.path, os.W_OK) if self.path.exists() else False
        }
        
        super().__init__(base_object=self.path, **properties)
        self._type_names = ['System.IO.FileInfo', 'System.IO.FileSystemInfo', 'System.MarshalByRefObject', 'System.Object']
        
    def _get_mode_string(self):
        """Get file mode string like PowerShell"""
        if not self.path.exists():
            return "------"
            
        mode = ""
        if self.path.is_dir():
            mode += "d"
        else:
            mode += "-"
            
        # Read/Write/Execute permissions (simplified)
        mode += "r" if os.access(self.path, os.R_OK) else "-"
        mode += "w" if os.access(self.path, os.W_OK) else "-"
        mode += "x" if os.access(self.path, os.X_OK) else "-"
        mode += "---"  # Group and other permissions (not implemented)
        
        return mode
        
    def _get_attributes(self):
        """Get file attributes"""
        if not self.path.exists():
            return []
            
        attrs = []
        if self.path.is_dir():
            attrs.append("Directory")
        if self.path.name.startswith('.'):
            attrs.append("Hidden")
        if not os.access(self.path, os.W_OK):
            attrs.append("ReadOnly")
            
        return attrs

class DirectoryInfo(PSObject):
    """Represents directory information similar to PowerShell's DirectoryInfo"""
    
    def __init__(self, path):
        self.path = Path(path)
        stat = self.path.stat() if self.path.exists() else None
        
        properties = {
            'Name': self.path.name,
            'FullName': str(self.path.absolute()),
            'Parent': DirectoryInfo(self.path.parent) if self.path.parent != self.path else None,
            'Root': DirectoryInfo(self.path.root),
            'Exists': self.path.exists(),
            'CreationTime': datetime.datetime.fromtimestamp(stat.st_ctime) if stat else None,
            'LastWriteTime': datetime.datetime.fromtimestamp(stat.st_mtime) if stat else None,
            'LastAccessTime': datetime.datetime.fromtimestamp(stat.st_atime) if stat else None,
            'Mode': self._get_mode_string(),
            'Attributes': self._get_attributes()
        }
        
        super().__init__(base_object=self.path, **properties)
        self._type_names = ['System.IO.DirectoryInfo', 'System.IO.FileSystemInfo', 'System.MarshalByRefObject', 'System.Object']
        
    def _get_mode_string(self):
        """Get directory mode string"""
        if not self.path.exists():
            return "d-----"
            
        mode = "d"
        mode += "r" if os.access(self.path, os.R_OK) else "-"
        mode += "w" if os.access(self.path, os.W_OK) else "-"
        mode += "x" if os.access(self.path, os.X_OK) else "-"
        mode += "---"
        
        return mode
        
    def _get_attributes(self):
        """Get directory attributes"""
        if not self.path.exists():
            return []
            
        attrs = ["Directory"]
        if self.path.name.startswith('.'):
            attrs.append("Hidden")
            
        return attrs

class ProcessInfo(PSObject):
    """Represents process information similar to PowerShell's Process"""
    
    def __init__(self, pid, name, cpu_percent=0.0, memory_mb=0, status="Running"):
        properties = {
            'Id': pid,
            'ProcessName': name,
            'Name': name,
            'CPU': cpu_percent,
            'Memory': memory_mb * 1024 * 1024,  # Convert to bytes
            'WorkingSet': memory_mb * 1024 * 1024,
            'Status': status,
            'StartTime': datetime.datetime.now(),
            'HasExited': status != "Running"
        }
        
        super().__init__(**properties)
        self._type_names = ['System.Diagnostics.Process', 'System.ComponentModel.Component', 'System.MarshalByRefObject', 'System.Object']

class ServiceInfo(PSObject):
    """Represents service information similar to PowerShell's ServiceController"""
    
    def __init__(self, name, display_name=None, status="Running", start_type="Automatic"):
        properties = {
            'Name': name,
            'DisplayName': display_name or name,
            'Status': status,
            'StartType': start_type,
            'ServiceType': 'Win32OwnProcess',
            'CanPauseAndContinue': False,
            'CanShutdown': False,
            'CanStop': True
        }
        
        super().__init__(**properties)
        self._type_names = ['System.ServiceProcess.ServiceController', 'System.ComponentModel.Component', 'System.MarshalByRefObject', 'System.Object']

class PSCustomObject(PSObject):
    """PowerShell custom object - equivalent to [PSCustomObject]"""
    
    def __init__(self, **properties):
        super().__init__(**properties)
        self._type_names = ['PSCustomObject', 'PSObject', 'Object']
        
    def to_string(self):
        """Format as PowerShell custom object"""
        if not self._properties:
            return "PSCustomObject"
            
        max_key_length = max(len(str(k)) for k in self._properties.keys())
        lines = []
        
        for key, value in self._properties.items():
            key_str = str(key).ljust(max_key_length)
            if isinstance(value, (list, tuple)):
                value_str = f"[{', '.join(str(v) for v in value)}]"
            elif isinstance(value, dict):
                value_str = f"@{{{', '.join(f'{k}={v}' for k, v in value.items())}}}"
            else:
                value_str = str(value)
            lines.append(f"{key_str} : {value_str}")
            
        return "\n".join(lines)

class PSCommandInfo(PSObject):
    """Information about PowerShell commands"""
    
    def __init__(self, name, command_type="Cmdlet", module=None, definition=""):
        properties = {
            'Name': name,
            'CommandType': command_type,
            'Definition': definition,
            'Module': module,
            'Source': module.name if module else "",
            'Version': module.version if module else "",
            'Visibility': 'Public'
        }
        
        super().__init__(**properties)
        self._type_names = ['System.Management.Automation.CmdletInfo', 'System.Management.Automation.CommandInfo', 'System.Object']

class ErrorRecord(PSObject):
    """PowerShell error record"""
    
    def __init__(self, exception, error_id="", category="NotSpecified", target_object=None):
        properties = {
            'Exception': exception,
            'ErrorDetails': str(exception),
            'FullyQualifiedErrorId': error_id,
            'CategoryInfo': PSObject(Category=category),
            'TargetObject': target_object,
            'InvocationInfo': PSObject(MyCommand=PSObject(Name=""))
        }
        
        super().__init__(**properties)
        self._type_names = ['System.Management.Automation.ErrorRecord', 'System.Object']
        
    def __str__(self):
        return str(self.Exception)

def ConvertToPSObject(obj):
    """Convert Python object to PowerShell object"""
    if isinstance(obj, PSObject):
        return obj
    elif isinstance(obj, dict):
        return PSObject(**obj)
    elif isinstance(obj, (list, tuple)):
        return [ConvertTo-PSObject(item) for item in obj]
    else:
        return PSObject(base_object=obj)