from argparse import ArgumentParser
import json
import sys

from .desk import Desk, WORK
from .values import Refusal, invalid, number, wire


def payload(text):
    if text.startswith('@'):
        from pathlib import Path

        text = Path(text[1:]).read_text()
    elif text == '-':
        text = sys.stdin.read()
    try:
        return json.loads(text)
    except ValueError as exc:
        raise invalid('request body is not JSON') from exc


def parser():
    app = ArgumentParser(description='glass position and impression desk')
    app.add_argument('--log', default='glass.sqlite')
    routes = app.add_subparsers(dest='verb', required=True)
    call = routes.add_parser('call', help='send a work command')
    call.add_argument('command', choices=tuple(WORK))
    call.add_argument('request')
    routes.add_parser('demo', help='commission a straight scale and deliver a cut')
    run = routes.add_parser('serve')
    run.add_argument('--port', type=int, default=24060)
    run.add_argument('--host', default='127.0.0.1')
    timing = routes.add_parser('bench')
    timing.add_argument('--glasses', type=int, default=12)
    fault = routes.add_parser('fault-replay')
    fault.add_argument('--count', type=int, default=12)
    fault.add_argument('--seed', type=int, default=1675)
    return app


def main(argv=None):
    args = parser().parse_args(argv)
    if args.verb == 'serve':
        from .http import GlassListener

        with GlassListener(args.log, args.host, args.port) as listener:
            print(wire({'host': args.host, 'port': listener.server_port}), flush=True)
            listener.serve_forever(poll_interval=.03)
        return 0
    try:
        if args.verb == 'call':
            result = Desk(args.log).run(args.command, payload(args.request))
        elif args.verb == 'demo':
            from .practice import demo

            result = demo(args.log)
        elif args.verb == 'bench':
            from .practice import bench

            result = bench(number(args.glasses, 1, 250))
        else:
            from .practice import fault_replay

            result = fault_replay(number(args.count, 1, 500), args.seed)
    except Refusal as exc:
        print(wire(exc.view()), file=sys.stderr)
        return 1
    print(wire(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
