#!/usr/bin/env python3
"""
Microsoft PowerShell Implementation in Python
Main entry point and core engine
"""

import sys
import os
import argparse
import traceback
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from powershell_engine import PowerShellEngine
from powershell_parser import PowerShellParser
from powershell_executor import PowerShellExecutor
from powershell_objects import PSObject
from powershell_exceptions import PowerShellException

class PowerShell:
    """Main PowerShell class that orchestrates all components"""
    
    def __init__(self):
        self.engine = PowerShellEngine()
        self.parser = PowerShellParser()
        self.executor = PowerShellExecutor(self.engine)
        self.interactive_mode = False
        
    def run_script(self, script_path):
        """Execute a PowerShell script file"""
        try:
            with open(script_path, 'r', encoding='utf-8-sig') as f:
                script_content = f.read()
            
            self.engine.set_variable('$PSScriptRoot', str(Path(script_path).parent))
            self.engine.set_variable('$PSCommandPath', str(Path(script_path).absolute()))
            
            return self.execute_script(script_content)
            
        except FileNotFoundError:
            raise PowerShellException(f"Cannot find path '{script_path}' because it does not exist.")
        except Exception as e:
            raise PowerShellException(f"Error executing script: {str(e)}")
    
    def execute_script(self, script_content):
        """Execute PowerShell script content"""
        try:
            parsed_commands = self.parser.parse(script_content)
            results = []
            
            for command in parsed_commands:
                result = self.executor.execute(command)
                if result is not None:
                    results.append(result)
                    
            return results
            
        except PowerShellException:
            raise
        except Exception as e:
            raise PowerShellException(f"Execution error: {str(e)}")
    
    def execute_command(self, command_line):
        """Execute a single PowerShell command"""
        try:
            parsed_command = self.parser.parse_single(command_line)
            return self.executor.execute(parsed_command)
        except Exception as e:
            if self.interactive_mode:
                print(f"PowerShell error: {str(e)}")
                return None
            else:
                raise
    
    def start_interactive(self):
        """Start interactive PowerShell session"""
        self.interactive_mode = True
        print("Windows PowerShell")
        print("Copyright (C) Microsoft Corporation. All rights reserved.")
        print()
        print("Try the new cross-platform PowerShell https://aka.ms/pscore6")
        print()
        
        while True:
            try:
                # Display prompt
                location = self.engine.get_location()
                prompt = f"PS {location}> "
                
                try:
                    command_line = input(prompt)
                except (EOFError, KeyboardInterrupt):
                    print("\nExiting PowerShell...")
                    break
                
                if not command_line.strip():
                    continue
                
                if command_line.lower() in ['exit', 'quit']:
                    break
                
                # Execute command
                result = self.execute_command(command_line)
                
                # Display result
                if result is not None:
                    self.display_result(result)
                    
            except KeyboardInterrupt:
                print("^C")
                continue
            except Exception as e:
                print(f"PowerShell error: {str(e)}")
                continue
    
    def display_result(self, result):
        """Display command result in PowerShell format"""
        if isinstance(result, (list, tuple)):
            for item in result:
                print(self.format_object(item))
        else:
            print(self.format_object(result))
    
    def format_object(self, obj):
        """Format object for display"""
        if isinstance(obj, PSObject):
            return obj.to_string()
        elif isinstance(obj, dict):
            lines = []
            for key, value in obj.items():
                lines.append(f"{key}: {value}")
            return "\n".join(lines)
        elif isinstance(obj, (list, tuple)):
            return "\n".join(str(item) for item in obj)
        else:
            return str(obj)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='PowerShell Implementation in Python')
    parser.add_argument('-File', dest='file', help='Execute the specified script file')
    parser.add_argument('-Command', dest='command', help='Execute the specified command')
    parser.add_argument('-ExecutionPolicy', dest='execution_policy', 
                       choices=['Restricted', 'AllSigned', 'RemoteSigned', 'Unrestricted', 'Bypass'],
                       help='Set execution policy')
    parser.add_argument('-NoProfile', action='store_true', help='Do not load PowerShell profile')
    parser.add_argument('-NonInteractive', action='store_true', help='Non-interactive mode')
    parser.add_argument('-WindowStyle', choices=['Normal', 'Minimized', 'Maximized', 'Hidden'],
                       help='Window style')
    parser.add_argument('-Version', action='version', version='PowerShell 7.4.0')
    
    args = parser.parse_args()
    
    # Create PowerShell instance
    powershell = PowerShell()
    
    try:
        if args.file:
            # Execute script file
            results = powershell.run_script(args.file)
            if results:
                for result in results:
                    if result is not None:
                        powershell.display_result(result)
        elif args.command:
            # Execute single command
            result = powershell.execute_command(args.command)
            if result is not None:
                powershell.display_result(result)
        else:
            # Interactive mode
            if not args.NonInteractive:
                powershell.start_interactive()
    
    except PowerShellException as e:
        print(f"PowerShell: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation was cancelled by the user.")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {str(e)}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()