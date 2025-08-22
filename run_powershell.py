#!/usr/bin/env python3
"""
PowerShell Runner - Execute .ps1 files and PowerShell commands
Usage: python run_powershell.py [script.ps1] or python run_powershell.py -c "command"
"""

import sys
import os
import argparse
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import PowerShell
from powershell_exceptions import PowerShellException

def main():
    """Main runner function"""
    parser = argparse.ArgumentParser(
        description='PowerShell Implementation - Run PowerShell scripts and commands',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python run_powershell.py script.ps1                    # Run PowerShell script
  python run_powershell.py -c "Get-ChildItem"           # Run single command  
  python run_powershell.py                              # Interactive mode
  python run_powershell.py -c "ls | sort"               # Pipeline command
  python run_powershell.py -File script.ps1 -Arg1 value # Run with arguments
        '''
    )
    
    parser.add_argument('script', nargs='?', help='PowerShell script file to execute (.ps1)')
    parser.add_argument('-c', '--command', help='Execute PowerShell command string')
    parser.add_argument('-File', dest='file_param', help='Specify script file (alternative syntax)')
    parser.add_argument('-ExecutionPolicy', 
                       choices=['Restricted', 'AllSigned', 'RemoteSigned', 'Unrestricted', 'Bypass'],
                       default='RemoteSigned',
                       help='Set execution policy (default: RemoteSigned)')
    parser.add_argument('-NoProfile', action='store_true', 
                       help='Do not load PowerShell profiles')
    parser.add_argument('-NonInteractive', action='store_true',
                       help='Run in non-interactive mode')
    parser.add_argument('-WindowStyle', choices=['Normal', 'Minimized', 'Maximized', 'Hidden'],
                       default='Normal', help='Set window style')
    parser.add_argument('-WorkingDirectory', help='Set initial working directory')
    parser.add_argument('-OutputFormat', choices=['Text', 'JSON', 'XML'], 
                       default='Text', help='Output format')
    parser.add_argument('-Encoding', default='utf-8', 
                       help='Character encoding for script files')
    parser.add_argument('-Version', action='version', 
                       version='PowerShell Implementation 1.0 (Python)')
    parser.add_argument('-Verbose', action='store_true',
                       help='Enable verbose output')
    parser.add_argument('-Debug', action='store_true',
                       help='Enable debug output')
    
    args, unknown_args = parser.parse_known_args()
    
    # Create PowerShell instance
    powershell = PowerShell()
    
    # Set execution policy
    powershell.engine.execution_policy = args.ExecutionPolicy
    
    # Set working directory
    if args.WorkingDirectory:
        try:
            os.chdir(args.WorkingDirectory)
            powershell.engine.current_location = Path(args.WorkingDirectory)
        except Exception as e:
            print(f"Warning: Could not set working directory: {e}", file=sys.stderr)
    
    # Set verbose/debug preferences
    if args.Verbose:
        powershell.engine.verbose_preference = 'Continue'
    if args.Debug:
        powershell.engine.debug_preference = 'Continue'
    
    try:
        # Determine what to execute
        script_file = args.script or args.file_param
        
        if args.command:
            # Execute command string
            result = powershell.execute_command(args.command)
            if result is not None:
                format_and_display_result(result, args.OutputFormat)
                
        elif script_file:
            # Execute script file
            script_path = Path(script_file)
            
            if not script_path.exists():
                print(f"Error: Script file '{script_file}' not found.", file=sys.stderr)
                sys.exit(1)
                
            if not script_path.suffix.lower() == '.ps1':
                print(f"Warning: Script file '{script_file}' does not have .ps1 extension.", file=sys.stderr)
            
            # Check execution policy
            if not can_execute_script(script_path, args.ExecutionPolicy):
                print(f"Execution Policy Error: Cannot execute script '{script_file}'.", file=sys.stderr)
                print(f"Current execution policy: {args.ExecutionPolicy}", file=sys.stderr)
                sys.exit(1)
            
            # Pass unknown arguments as script parameters
            if unknown_args:
                powershell.engine.set_variable('args', unknown_args)
            
            results = powershell.run_script(str(script_path))
            if results:
                for result in results:
                    if result is not None:
                        format_and_display_result(result, args.OutputFormat)
                        
        elif not args.NonInteractive:
            # Interactive mode
            print("PowerShell Implementation (Python)")
            print("Type 'exit' to quit, 'Get-Help' for help")
            print()
            powershell.start_interactive()
            
        else:
            # Non-interactive with no command
            print("Error: No command or script specified in non-interactive mode.", file=sys.stderr)
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(130)  # Standard exit code for Ctrl+C
        
    except PowerShellException as e:
        print(f"PowerShell Error: {e}", file=sys.stderr)
        sys.exit(1)
        
    except Exception as e:
        print(f"Fatal Error: {e}", file=sys.stderr)
        if args.Debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)

def can_execute_script(script_path, execution_policy):
    """Check if script can be executed based on execution policy"""
    policy = execution_policy.lower()
    
    if policy == 'unrestricted' or policy == 'bypass':
        return True
    elif policy == 'restricted':
        return False
    elif policy == 'remotesigned':
        # Allow local scripts, require signature for remote scripts
        # For simplicity, treat all scripts as local
        return True
    elif policy == 'allsigned':
        # Would need to check digital signatures
        # For now, allow execution
        return True
    else:
        return True

def format_and_display_result(result, output_format):
    """Format and display command result"""
    if output_format.lower() == 'json':
        display_json_result(result)
    elif output_format.lower() == 'xml':
        display_xml_result(result)
    else:
        display_text_result(result)

def display_text_result(result):
    """Display result in text format"""
    if isinstance(result, (list, tuple)):
        for item in result:
            print(format_object_text(item))
    else:
        print(format_object_text(result))

def display_json_result(result):
    """Display result in JSON format"""
    import json
    
    def convert_for_json(obj):
        if hasattr(obj, '_properties'):
            return obj._properties
        elif hasattr(obj, '__dict__'):
            return {k: v for k, v in obj.__dict__.items() if not k.startswith('_')}
        elif isinstance(obj, (list, tuple)):
            return [convert_for_json(item) for item in obj]
        elif isinstance(obj, dict):
            return obj
        else:
            return str(obj)
    
    converted = convert_for_json(result)
    print(json.dumps(converted, indent=2, default=str))

def display_xml_result(result):
    """Display result in XML format"""
    import xml.etree.ElementTree as ET
    
    root = ET.Element("PowerShellResult")
    
    def add_to_xml(parent, obj, name="Item"):
        if hasattr(obj, '_properties'):
            item_elem = ET.SubElement(parent, name)
            for key, value in obj._properties.items():
                add_to_xml(item_elem, value, key)
        elif isinstance(obj, (list, tuple)):
            for i, item in enumerate(obj):
                add_to_xml(parent, item, f"{name}_{i}")
        elif isinstance(obj, dict):
            item_elem = ET.SubElement(parent, name)
            for key, value in obj.items():
                add_to_xml(item_elem, value, key)
        else:
            elem = ET.SubElement(parent, name)
            elem.text = str(obj)
    
    add_to_xml(root, result)
    
    # Pretty print XML
    from xml.dom import minidom
    rough_string = ET.tostring(root, 'unicode')
    reparsed = minidom.parseString(rough_string)
    print(reparsed.toprettyxml(indent="  "))

def format_object_text(obj):
    """Format single object for text display"""
    if obj is None:
        return ""
    elif hasattr(obj, 'to_string'):
        return obj.to_string()
    elif isinstance(obj, dict):
        if len(obj) == 1:
            return str(next(iter(obj.values())))
        lines = []
        for key, value in obj.items():
            lines.append(f"{key}: {value}")
        return "\n".join(lines)
    elif isinstance(obj, (list, tuple)):
        return "\n".join(str(item) for item in obj)
    else:
        return str(obj)

if __name__ == '__main__':
    main()