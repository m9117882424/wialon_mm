from app.loader import load_yesterday


if __name__ == '__main__':
    loaded = load_yesterday()
    print(f'Loaded rows: {loaded}')
