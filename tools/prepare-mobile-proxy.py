"""Prepare a separate phone profile from existing local Tokyo-labelled nodes."""
import copy
import json
from pathlib import Path
import secrets
import yaml


def main():
    root = Path(__file__).resolve().parents[1]
    source = Path.home() / 'AppData/Roaming/io.github.clash-verge-rev.clash-verge-rev/clash-verge.yaml'
    current = yaml.safe_load(source.read_text(encoding='utf-8'))
    prefixes = ('\u4e1c\u4eac\u4f4f\u5b85-', '\u4e1c\u4eac\u4e13\u7ebf', '\u65e5\u672c\u4e13\u7ebf-')
    nodes = [copy.deepcopy(n) for n in current.get('proxies', [])
             if n.get('name', '').startswith(prefixes)]
    if not nodes:
        raise RuntimeError('No approved Tokyo/Japan nodes available')
    names = {n['name'] for n in nodes}
    for node in nodes:
        if node.get('dialer-proxy') not in (None, 'DIRECT', *names):
            raise RuntimeError('Tokyo node requires another proxy; manual review required')
    group = 'Tokyo-Only'
    output = root / '.local/mobile-proxy/Tokyo-Only.yaml'
    previous = yaml.safe_load(output.read_text(encoding='utf-8')) if output.exists() else {}
    controller_secret = previous.get('secret') or secrets.token_hex(32)
    ai = ['chatgpt.com', 'openai.com', 'oaistatic.com', 'oaiusercontent.com',
          'chatgptusercontent.com', 'claude.ai', 'claude.com', 'anthropic.com',
          'claudeusercontent.com', 'anthropicusercontent.com', 'auth0.com']
    domestic = ['bilibili.com', 'biliapi.net', 'biliapi.com', 'bilivideo.com',
                'bilivideo.cn', 'hdslb.com', 'biligame.com', 'b23.tv',
                'music.163.com', 'music.126.net', 'taptap.cn', 'taptap.com',
                'tapimg.com', 'taptapimg.com']
    apps = ['tv.danmaku.bili', 'com.bilibili.app.in', 'com.netease.cloudmusic',
            'com.taptap', 'com.taptap.pad']
    config = {
        'mixed-port': 7890, 'allow-lan': False, 'mode': 'rule', 'log-level': 'info',
        'external-controller': '127.0.0.1:9090', 'secret': controller_secret,
        'proxies': nodes,
        'proxy-groups': [{'name': group, 'type': 'fallback',
                          'proxies': [n['name'] for n in nodes], 'url': 'https://www.gstatic.com/generate_204',
                          'interval': 60, 'timeout': 6000, 'lazy': False}],
        'dns': {'enable': True, 'enhanced-mode': 'redir-host',
                'nameserver': ['223.5.5.5', '119.29.29.29'],
                'nameserver-policy': {'+.' + d: 'https://1.1.1.1/dns-query#' + group for d in ai}},
        'rules': ([f'DOMAIN-SUFFIX,{d},{group}' for d in ai]
                  + [f'PROCESS-NAME,{p},DIRECT' for p in apps]
                  + [f'DOMAIN-SUFFIX,{d},DIRECT' for d in domestic]
                  + ['IP-CIDR,127.0.0.0/8,DIRECT,no-resolve',
                     'IP-CIDR,192.168.0.0/16,DIRECT,no-resolve',
                     'IP-CIDR,10.0.0.0/8,DIRECT,no-resolve',
                     'IP-CIDR,172.16.0.0/12,DIRECT,no-resolve',
                     'GEOIP,CN,DIRECT', f'MATCH,{group}'])}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding='utf-8')
    print(json.dumps({'path': str(output), 'nodes': sorted(names),
                      'residential_status': 'provider label; independently unverified'}, ensure_ascii=True))


if __name__ == '__main__':
    main()
