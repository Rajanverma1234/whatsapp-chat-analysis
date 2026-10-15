import re
import pandas as pd

# Android export:  "10/22/25, 17:59 - "  or  "10/22/25, 5:59 pm - "
ANDROID_PATTERN = (r'^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4}),?\s(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?'
                   r'\s?([AaPp]\.?\s?[Mm]\.?)?\s[-–]\s')
# iOS export:      "[22/10/25, 5:59:12 PM] "  or  "[22/10/25, 17:59:12] "
IOS_PATTERN = (r'^\[(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4}),?\s(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?'
               r'\s?([AaPp]\.?\s?[Mm]\.?)?\]\s')


def _clean(data):
    # WhatsApp uses narrow no-break spaces / direction marks around the time in newer exports
    for ch in (' ', ' ', ' '):
        data = data.replace(ch, ' ')
    for ch in ('‎', '‏', '﻿'):
        data = data.replace(ch, '')
    return data.replace('\r\n', '\n')


def _build_dates(headers):
    parts = pd.DataFrame(headers, columns=['a', 'b', 'year', 'hour', 'minute', 'second', 'ampm'])
    a = parts['a'].astype(int)
    b = parts['b'].astype(int)

    # decide date order: month/day (default, US export) or day/month
    if (a > 12).any():
        day, month = a, b
    else:
        month, day = a, b

    year = parts['year'].astype(int)
    year = year.where(year >= 100, year + 2000)

    hour = parts['hour'].astype(int)
    ampm = parts['ampm'].str.replace(r'[.\s]', '', regex=True).str.upper()
    hour = hour.where(~((ampm == 'PM') & (hour != 12)), hour + 12)
    hour = hour.where(~((ampm == 'AM') & (hour == 12)), 0)

    return pd.to_datetime(pd.DataFrame({
        'year': year,
        'month': month,
        'day': day,
        'hour': hour,
        'minute': parts['minute'].astype(int),
        'second': parts['second'].replace('', '0').astype(int),
    }))


def preprocess(data):
    data = _clean(data)

    pattern = ANDROID_PATTERN
    if len(re.findall(IOS_PATTERN, data, flags=re.M)) > len(re.findall(ANDROID_PATTERN, data, flags=re.M)):
        pattern = IOS_PATTERN

    headers = re.findall(pattern, data, flags=re.M)
    if not headers:
        raise ValueError("Could not recognise the chat format. Please upload a WhatsApp chat exported as .txt")

    messages = re.split(pattern, data, flags=re.M)
    # re.split also returns the 7 captured groups for every header; keep only the message text
    messages = messages[8::8]

    df = pd.DataFrame({'user_message': messages, 'date': _build_dates(headers)})

    users = []
    messages = []
    for message in df['user_message']:
        entry = re.split(r'([\w\W]+?):\s', message)
        if entry[1:]:  # user name
            users.append(entry[1])
            messages.append(" ".join(entry[2:]))
        else:
            users.append('group_notification')
            messages.append(entry[0])

    df['user'] = users
    df['message'] = messages
    df.drop(columns=['user_message'], inplace=True)

    df['only_date'] = df['date'].dt.date
    df['year'] = df['date'].dt.year
    df['month_num'] = df['date'].dt.month
    df['month'] = df['date'].dt.month_name()
    df['day'] = df['date'].dt.day
    df['day_name'] = df['date'].dt.day_name()
    df['hour'] = df['date'].dt.hour
    df['minute'] = df['date'].dt.minute

    period = []
    for hour in df[['day_name', 'hour']]['hour']:
        if hour == 23:
            period.append(str(hour) + "-" + str('00'))
        elif hour == 0:
            period.append(str('00') + "-" + str(hour + 1))
        else:
            period.append(str(hour) + "-" + str(hour + 1))

    df['period'] = period

    return df
