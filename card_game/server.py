"""Server entry point."""

from card_game.network import Server


def main():
    server = Server(8000)
    # The server's threads are daemon threads, so keep the main thread alive
    # until the listening thread stops. Joining in short steps keeps Ctrl+C
    # working on Windows, where a plain join() cannot be interrupted.
    try:
        while server.thread.is_alive():
            server.thread.join(0.5)
    except KeyboardInterrupt:
        print('Server stopped')


if __name__ == '__main__':
    main()
