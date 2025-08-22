# PowerShell Test Script - test_script.ps1
# This script demonstrates various PowerShell features

param(
    [string]$Name = "World",
    [int]$Count = 1,
    [switch]$Verbose
)

Write-Host "PowerShell Test Script Starting..." -ForegroundColor Green

# Variables and basic operations
$message = "Hello, $Name!"
$numbers = 1, 2, 3, 4, 5

Write-Output "Message: $message"
Write-Output "Numbers: $numbers"

# Loops and conditionals
if ($Count -gt 1) {
    Write-Host "Running $Count times"
    for ($i = 1; $i -le $Count; $i++) {
        Write-Output "Iteration $i: $message"
    }
} else {
    Write-Output $message
}

# File system operations
Write-Host "`nFile System Operations:" -ForegroundColor Yellow
$currentLocation = Get-Location
Write-Output "Current location: $currentLocation"

# List current directory contents
Write-Host "Directory contents:"
Get-ChildItem | Select-Object Name, Length, LastWriteTime | Format-Table

# Process information
Write-Host "`nProcess Information:" -ForegroundColor Yellow
Get-Process | Select-Object -First 5 | Format-Table Name, Id, CPU

# Array operations
Write-Host "`nArray Operations:" -ForegroundColor Yellow
$fruits = @("Apple", "Banana", "Orange", "Grape")
Write-Output "Fruits: $($fruits -join ', ')"
Write-Output "Sorted fruits: $($fruits | Sort-Object)"
Write-Output "Fruit count: $($fruits.Count)"

# Hash table
Write-Host "`nHash Table Operations:" -ForegroundColor Yellow
$person = @{
    Name = "John Doe"
    Age = 30
    City = "New York"
}
Write-Output "Person information:"
$person.GetEnumerator() | ForEach-Object { Write-Output "  $($_.Key): $($_.Value)" }

# Pipeline operations
Write-Host "`nPipeline Operations:" -ForegroundColor Yellow
1..10 | Where-Object { $_ % 2 -eq 0 } | ForEach-Object { "Even number: $_" }

# Custom objects
Write-Host "`nCustom Objects:" -ForegroundColor Yellow
$customObj = [PSCustomObject]@{
    ComputerName = $env:COMPUTERNAME
    UserName = $env:USERNAME
    PowerShellVersion = $PSVersionTable.PSVersion
    Timestamp = Get-Date
}
$customObj | Format-List

# Error handling
Write-Host "`nError Handling:" -ForegroundColor Yellow
try {
    $nonExistentFile = Get-Content "non_existent_file.txt" -ErrorAction Stop
} catch {
    Write-Warning "Caught expected error: $($_.Exception.Message)"
}

# Functions
Write-Host "`nFunction Example:" -ForegroundColor Yellow
function Get-Square {
    param([int]$Number)
    return $Number * $Number
}

Write-Output "Square of 5: $(Get-Square -Number 5)"
Write-Output "Square of 7: $(Get-Square 7)"

# String operations
Write-Host "`nString Operations:" -ForegroundColor Yellow
$testString = "PowerShell is awesome!"
Write-Output "Original: $testString"
Write-Output "Upper case: $($testString.ToUpper())"
Write-Output "Length: $($testString.Length)"
Write-Output "Contains 'Shell': $($testString.Contains('Shell'))"
Write-Output "Split by space: $($testString -split ' ')"

# Date and time
Write-Host "`nDate and Time:" -ForegroundColor Yellow
$currentDate = Get-Date
Write-Output "Current date/time: $currentDate"
Write-Output "Formatted date: $($currentDate.ToString('yyyy-MM-dd HH:mm:ss'))"
Write-Output "Day of week: $($currentDate.DayOfWeek)"

# Mathematical operations
Write-Host "`nMathematical Operations:" -ForegroundColor Yellow
$a = 15
$b = 4
Write-Output "$a + $b = $($a + $b)"
Write-Output "$a - $b = $($a - $b)"
Write-Output "$a * $b = $($a * $b)"
Write-Output "$a / $b = $($a / $b)"
Write-Output "$a % $b = $($a % $b)"

# Comparison operations
Write-Host "`nComparison Operations:" -ForegroundColor Yellow
Write-Output "15 -eq 15: $(15 -eq 15)"
Write-Output "15 -ne 10: $(15 -ne 10)"
Write-Output "15 -gt 10: $(15 -gt 10)"
Write-Output "15 -le 20: $(15 -le 20)"
Write-Output "'Hello' -like 'H*': $('Hello' -like 'H*')"

# Working with collections
Write-Host "`nCollection Operations:" -ForegroundColor Yellow
$numbers = 1..20
$evenNumbers = $numbers | Where-Object { $_ % 2 -eq 0 }
$sum = $numbers | Measure-Object -Sum | Select-Object -ExpandProperty Sum
$max = $numbers | Measure-Object -Maximum | Select-Object -ExpandProperty Maximum

Write-Output "Numbers 1-20 sum: $sum"
Write-Output "Maximum: $max"
Write-Output "Even numbers: $($evenNumbers -join ', ')"

# Environment variables
Write-Host "`nEnvironment Variables:" -ForegroundColor Yellow
Write-Output "Computer Name: $env:COMPUTERNAME"
Write-Output "User Name: $env:USERNAME"
Write-Output "PowerShell Home: $PSHOME"
Write-Output "Current Path: $PWD"

# JSON operations (if supported)
Write-Host "`nJSON Operations:" -ForegroundColor Yellow
$jsonData = @{
    Name = "Test Data"
    Version = "1.0"
    Items = @("Item1", "Item2", "Item3")
} | ConvertTo-Json

Write-Output "JSON Data:"
Write-Output $jsonData

# Final message
Write-Host "`nScript execution completed successfully!" -ForegroundColor Green

if ($Verbose) {
    Write-Host "Verbose output enabled - showing additional details" -ForegroundColor Cyan
    Write-Host "Script location: $PSScriptRoot" -ForegroundColor Cyan
    Write-Host "Command path: $PSCommandPath" -ForegroundColor Cyan
}