#!/usr/bin/env python3
"""autoextractallcommand组和command的真实签名"""

import sys
import os

os.chdir(os.path.dirname(os.path.dirname(__file__)))

from engine.cli import cli


def extract_command_signatures(cmd, parent_path=""):
    """递归extractcommand签名"""
    results = []
    
    if hasattr(cmd, 'commands'):
        for name, subcmd in cmd.commands.items():
            full_path = f"{parent_path} {name}" if parent_path else name
            results.extend(extract_command_signatures(subcmd, full_path))
    else:
        options = []
        if hasattr(cmd, 'params'):
            for param in cmd.params:
                if hasattr(param, 'opts'):
                    for opt in param.opts:
                        if opt.startswith('--'):
                            required = getattr(param, 'required', False)
                            options.append({
                                'name': opt,
                                'required': required,
                                'type': str(getattr(param, 'type', '')),
                            })
        
        results.append({
            'path': parent_path.strip(),
            'command': cmd.name,
            'options': options,
        })
    
    return results


def main():
    signatures = extract_command_signatures(cli)
    
    groups = {}
    for sig in signatures:
        parts = sig['path'].split()
        if len(parts) >= 1:
            group_name = parts[0]
            subcmd_name = sig['command']
            
            if group_name not in groups:
                groups[group_name] = []
            
            # 避免重复command
            existing_cmds = [c['command'] for c in groups[group_name]]
            if subcmd_name not in existing_cmds:
                groups[group_name].append({
                    'command': subcmd_name,
                    'options': sig['options'],
                })
    
    print("command_groups = [")
    for group_name, commands in sorted(groups.items()):
        print(f"    {{'name': '{group_name}', 'commands': [")
        for cmd in commands:
            args = []
            for opt in cmd['options']:
                if opt['required']:
                    opt_name = opt['name'][2:]
                    if 'Choice' in opt['type'] or 'choice' in opt['type'].lower():
                        args.append(f"--{opt_name}")
                        args.append("test")
                    elif 'int' in opt['type'] or 'float' in opt['type']:
                        args.append(f"--{opt_name}")
                        args.append("1")
                    elif 'bool' in opt['type'] or 'flag' in opt['type'].lower():
                        pass
                    else:
                        args.append(f"--{opt_name}")
                        args.append("test")
            
            cmd_str = f'["{cmd["command"]}"'
            if args:
                cmd_str += ", " + ", ".join(f'"{a}"' for a in args)
            cmd_str += "]"
            
            print(f"        {cmd_str},")
        print("    ]},")
    print("]")


if __name__ == "__main__":
    main()