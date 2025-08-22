"""
PowerShell Exceptions - Exception classes for PowerShell errors
"""

class PowerShellException(Exception):
    """Base PowerShell exception"""
    
    def __init__(self, message, error_id="", category="NotSpecified", target_object=None):
        super().__init__(message)
        self.message = message
        self.error_id = error_id
        self.category = category
        self.target_object = target_object
        
    def __str__(self):
        return self.message

class PowerShellParseException(PowerShellException):
    """PowerShell parsing exception"""
    
    def __init__(self, message, line=0, column=0):
        super().__init__(message, "ParseError", "ParserError")
        self.line = line
        self.column = column

class PowerShellRuntimeException(PowerShellException):
    """PowerShell runtime exception"""
    
    def __init__(self, message, command_name=""):
        super().__init__(message, "RuntimeError", "InvalidOperation")
        self.command_name = command_name

class PowerShellParameterException(PowerShellException):
    """PowerShell parameter exception"""
    
    def __init__(self, message, parameter_name=""):
        super().__init__(message, "ParameterBindingFailed", "InvalidArgument")
        self.parameter_name = parameter_name

class PowerShellCommandNotFoundException(PowerShellException):
    """PowerShell command not found exception"""
    
    def __init__(self, command_name):
        message = f"The term '{command_name}' is not recognized as the name of a cmdlet, function, script file, or operable program."
        super().__init__(message, "CommandNotFound", "ObjectNotFound", command_name)
        self.command_name = command_name

class PowerShellFileNotFoundException(PowerShellException):
    """PowerShell file not found exception"""
    
    def __init__(self, file_path):
        message = f"Cannot find path '{file_path}' because it does not exist."
        super().__init__(message, "PathNotFound", "ObjectNotFound", file_path)
        self.file_path = file_path

class PowerShellAccessDeniedException(PowerShellException):
    """PowerShell access denied exception"""
    
    def __init__(self, path):
        message = f"Access to the path '{path}' is denied."
        super().__init__(message, "UnauthorizedAccess", "PermissionDenied", path)
        self.path = path

class PowerShellExecutionPolicyException(PowerShellException):
    """PowerShell execution policy exception"""
    
    def __init__(self, file_path):
        message = f"File {file_path} cannot be loaded because running scripts is disabled on this system."
        super().__init__(message, "UnauthorizedAccess", "SecurityError", file_path)
        self.file_path = file_path

class PowerShellArgumentException(PowerShellException):
    """PowerShell argument exception"""
    
    def __init__(self, message, parameter_name=""):
        super().__init__(message, "ParameterArgumentValidationError", "InvalidData")
        self.parameter_name = parameter_name

class PowerShellItemNotFoundException(PowerShellException):
    """PowerShell item not found exception"""
    
    def __init__(self, item_name, item_type="Item"):
        message = f"Cannot find {item_type.lower()} with name '{item_name}'."
        super().__init__(message, "ItemNotFound", "ObjectNotFound", item_name)
        self.item_name = item_name
        self.item_type = item_type

class PowerShellInvalidOperationException(PowerShellException):
    """PowerShell invalid operation exception"""
    
    def __init__(self, message, operation=""):
        super().__init__(message, "InvalidOperation", "InvalidOperation")
        self.operation = operation

class PowerShellNotImplementedException(PowerShellException):
    """PowerShell not implemented exception"""
    
    def __init__(self, feature_name):
        message = f"The feature '{feature_name}' is not implemented in this PowerShell implementation."
        super().__init__(message, "NotImplemented", "NotImplemented", feature_name)
        self.feature_name = feature_name