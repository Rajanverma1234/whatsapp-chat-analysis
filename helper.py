import os
from urlextract import URLExtract
from wordcloud import WordCloud
import pandas as pd
from collections import Counter
import emoji

extract = URLExtract()

DAY_ORDER = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTH_ORDER = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
               'August', 'September', 'October', 'November', 'December']
PERIOD_ORDER = ['00-1'] + [f"{h}-{h + 1}" for h in range(1, 23)] + ['23-00']

STOP_WORDS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stop_hinglish.txt')


def _load_stop_words():
    with open(STOP_WORDS_PATH, 'r', encoding='utf-8') as f:
        return set(f.read().split())


def _filter(selected_user, df):
    if selected_user != 'Overall':
        df = df[df['user'] == selected_user]
    return df


def _text_messages(selected_user, df):
    df = _filter(selected_user, df)
    temp = df[df['user'] != 'group_notification']
    return temp[temp['message'].str.strip() != '<Media omitted>']


def fetch_stats(selected_user, df):

    df = _filter(selected_user, df)

    # fetch the number of messages
    num_messages = df.shape[0]

    # fetch the total number of words
    words = []
    for message in df['message']:
        words.extend(message.split())

    # fetch number of media messages
    num_media_messages = df[df['message'].str.strip() == '<Media omitted>'].shape[0]

    # fetch number of links shared
    links = []
    for message in df['message']:
        links.extend(extract.find_urls(message))

    return num_messages, len(words), num_media_messages, len(links)


def most_busy_users(df):
    counts = df[df['user'] != 'group_notification']['user'].value_counts()
    x = counts.head(10)
    new_df = pd.DataFrame({
        'name': counts.index,
        'messages': counts.values,
        'percent': (counts.values / counts.sum() * 100).round(2),
    })
    return x, new_df


def create_wordcloud(selected_user, df):

    stop_words = _load_stop_words()
    temp = _text_messages(selected_user, df)

    def remove_stop_words(message):
        y = []
        for word in message.lower().split():
            if word not in stop_words:
                y.append(word)
        return " ".join(y)

    text = temp['message'].apply(remove_stop_words).str.cat(sep=" ").strip()
    if not text:
        return None

    wc = WordCloud(width=900, height=450, min_font_size=10, mode='RGBA',
                   background_color=None, colormap='summer', prefer_horizontal=0.9)
    return wc.generate(text)


def most_common_words(selected_user, df):

    stop_words = _load_stop_words()
    temp = _text_messages(selected_user, df)

    words = []

    for message in temp['message']:
        for word in message.lower().split():
            if word not in stop_words:
                words.append(word)

    most_common_df = pd.DataFrame(Counter(words).most_common(20), columns=['word', 'count'])
    return most_common_df


def emoji_helper(selected_user, df):
    df = _filter(selected_user, df)

    emojis = []
    for message in df['message']:
        emojis.extend([c for c in message if c in emoji.EMOJI_DATA])

    emoji_df = pd.DataFrame(Counter(emojis).most_common(), columns=['emoji', 'count'])

    return emoji_df


def monthly_timeline(selected_user, df):

    df = _filter(selected_user, df)

    timeline = df.groupby(['year', 'month_num', 'month']).count()['message'].reset_index()
    timeline['time'] = timeline['month'].str[:3] + " " + timeline['year'].astype(str)

    return timeline


def daily_timeline(selected_user, df):

    df = _filter(selected_user, df)

    daily_timeline = df.groupby('only_date').count()['message'].reset_index()

    return daily_timeline


def week_activity_map(selected_user, df):

    df = _filter(selected_user, df)

    return df['day_name'].value_counts().reindex(DAY_ORDER, fill_value=0)


def month_activity_map(selected_user, df):

    df = _filter(selected_user, df)

    return df['month'].value_counts().reindex(MONTH_ORDER, fill_value=0)


def activity_heatmap(selected_user, df):

    df = _filter(selected_user, df)

    user_heatmap = df.pivot_table(index='day_name', columns='period', values='message', aggfunc='count').fillna(0)

    return user_heatmap.reindex(index=DAY_ORDER, columns=PERIOD_ORDER, fill_value=0)
