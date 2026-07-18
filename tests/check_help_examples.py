#!/usr/bin/env python3
"""checkCLI帮助scenarioexample的command参正确"""

import subprocess
import json
import re
from engine.cli import cli

def get_command_params(group_name, cmd_name):
    """getcommand的必需参"""
    try:
        result = subprocess.run(
            ['python3', '-m', 'engine.cli', '--site', 'moduleslink', group_name, cmd_name, '--help'],
            capture_output=True, text=True, cwd='/home/ght/tools/sitecreat'
        )
        output = result.stdout
        
        required_params = []
        lines = output.split('\n')
        
        current_param = None
        for line in lines:
            match = re.search(r'--(\S+)', line)
            if match:
                current_param = match.group(1)
            
            if '[required]' in line and current_param:
                if current_param not in ['help', 'h']:
                    required_params.append(f'--{current_param}')
                current_param = None
        
        return list(set(required_params))
    except Exception as e:
        return []

def parse_command(cmd_str):
    """parsecommand字符串, extract组名, command和参"""
    # removesitecreat前缀
    if cmd_str.startswith('sitecreat'):
        cmd_str = cmd_str[9:].strip()
    
    # remove--site参
    cmd_str = re.sub(r'--site\s+\S+', '', cmd_str).strip()
    
    # extract组名和command
    parts = re.split(r'\s+', cmd_str)
    parts = [p for p in parts if p and not p.startswith('--')]
    
    if len(parts) >= 2:
        group_name = parts[0]
        cmd_name = parts[1]
        return group_name, cmd_name
    return None, None

def check_scenario_examples():
    """checkscenarioexample的command"""
    from engine.cli_group import SiteCreatGroup
    
    errors = []
    
    for scenario in SiteCreatGroup.SCENARIOS:
        for cmd_str, desc in scenario['commands']:
            group_name, cmd_name = parse_command(cmd_str)
            if not group_name:
                continue
            
            required_params = get_command_params(group_name, cmd_name)
            if required_params:
                for param in required_params:
                    if param not in cmd_str:
                        errors.append({
                            'scenario': scenario['title'],
                            'command': cmd_str,
                            'missing_param': param,
                            'description': desc
                        })
    
    return errors

if __name__ == '__main__':
    errors = check_scenario_examples()
    
    if errors:
        print("❌ 发现以下scenarioexample缺少必需参:")
        for error in errors:
            print(f"\nscenario: {error['scenario']}")
            print(f"command: {error['command']}")
            print(f"缺少: {error['missing_param']}")
            print(f"description: {error['description']}")
        print(f"\n总计发现 {len(errors)} error")
    else:
        print("✅ allscenarioexample的command参都正确! ")