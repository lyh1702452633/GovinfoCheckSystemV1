from flask import Blueprint, render_template, flash, redirect, url_for, request, jsonify
from flask_login import current_user, login_user, logout_user, login_required
from app import db, login
from app.models import User, Role
from urllib.parse import urlsplit, quote_plus
import requests
from bs4 import BeautifulSoup

bp = Blueprint('main', __name__)

@login.user_loader
def load_user(id):
    return db.session.get(User, int(id))

@bp.route('/')
@login_required
def index():
    return render_template('index.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash('用户名或密码错误', 'error')
            return redirect(url_for('main.login'))
        
        login_user(user)
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('main.index')
        return redirect(next_page)
        
    return render_template('login.html')

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.login'))

@bp.route('/test')
def test():
    return "系统运行正常！"

@bp.route('/api/news')
@login_required
def api_news():
    keyword = request.args.get('keyword', '').strip()
    if not keyword:
        return jsonify({'code': 1, 'msg': '缺少keyword参数', 'data': []}), 400

    base_url = 'https://www.baidu.com/s'
    params = {
        'ie': 'utf-8',
        'medium': '0',
        'rtt': '1',
        'bsst': '1',
        'rsv_dl': 'news_t_sk',
        'cl': '2',
        'wd': keyword,
        'tn': 'news',
        'rsv_bp': '1',
        'rsv_btype': 't',
        'f': '8'
    }

    headers = {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'accept-language': 'zh-CN,zh;q=0.9',
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'referer': f'https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tn=news&rsv_dl=ns_pc&word={quote_plus(keyword)}'
    }

    try:
        resp = requests.get(base_url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        return jsonify({'code': 2, 'msg': '抓取失败', 'error': str(e), 'data': []}), 502

    soup = BeautifulSoup(resp.text, 'html.parser')
    results = []

    blocks = soup.select('div.result, div.c-container')
    if not blocks:
        blocks = soup.select('div.news, div#news, div#content_left .result, div#content_left .c-container')

    session = requests.Session()
    for b in blocks:
        a = b.select_one('h3.c-title a') or b.select_one('h3 a') or b.select_one('a')
        title = a.get_text(strip=True) if a else ''
        url = a['href'] if a and a.has_attr('href') else ''
        final_url = url
        if url:
            try:
                r2 = session.head(url, headers=headers, allow_redirects=True, timeout=5)
                final_url = r2.url or url
            except Exception:
                final_url = url

        summary_el = b.select_one('.c-summary') or b.select_one('.c-span-last') or b.select_one('p, .news-desc')
        summary = summary_el.get_text(' ', strip=True) if summary_el else ''

        img_el = b.select_one('img')
        cover = ''
        if img_el:
            cover = img_el.get('src') or img_el.get('data-src') or img_el.get('data-thumb') or ''

        source_el = b.select_one('.c-author') or b.select_one('.source')
        source = ''
        if source_el:
            txt = source_el.get_text(' ', strip=True)
            source = txt.split()[0] if txt else ''

        if title or url:
            results.append({
                'title': title,
                'summary': summary,
                'cover': cover,
                'url': final_url,
                'source': source
            })

    if not results:
        try:
            alt_url = 'https://news.baidu.com/search'
            alt_params = {
                'word': keyword,
                'tn': 'news',
                'from': 'news',
                'cl': '2',
                'rn': '20',
                'ct': '1'
            }
            alt_headers = headers.copy()
            alt_headers['referer'] = f'https://news.baidu.com/search?word={quote_plus(keyword)}&tn=news'
            alt_resp = requests.get(alt_url, params=alt_params, headers=alt_headers, timeout=10)
            alt_resp.raise_for_status()
            alt_soup = BeautifulSoup(alt_resp.text, 'html.parser')
            alt_blocks = alt_soup.select('div.result') or alt_soup.select('div#content_left .result')

            session = requests.Session()
            for b in alt_blocks:
                a = b.select_one('h3 a')
                title = a.get_text(strip=True) if a else ''
                url = a['href'] if a and a.has_attr('href') else ''
                final_url = url
                if url:
                    try:
                        r2 = session.head(url, headers=alt_headers, allow_redirects=True, timeout=5)
                        final_url = r2.url or url
                    except Exception:
                        final_url = url

                summary_el = b.select_one('.c-summary') or b.select_one('p')
                summary = summary_el.get_text(' ', strip=True) if summary_el else ''

                img_el = b.select_one('img')
                cover = ''
                if img_el:
                    cover = img_el.get('src') or img_el.get('data-src') or ''

                source_el = b.select_one('.c-author')
                source = ''
                if source_el:
                    txt = source_el.get_text(' ', strip=True)
                    source = txt.split()[0] if txt else ''

                if title or url:
                    results.append({
                        'title': title,
                        'summary': summary,
                        'cover': cover,
                        'url': final_url,
                        'source': source
                    })
        except Exception:
            pass

    if not results:
        anchors = soup.select('h3 a')
        session = requests.Session()
        for a in anchors[:20]:
            title = a.get_text(strip=True)
            url = a['href'] if a.has_attr('href') else ''
            if not url or not title:
                continue
            final_url = url
            try:
                r2 = session.head(url, headers=headers, allow_redirects=True, timeout=5)
                final_url = r2.url or url
            except Exception:
                final_url = url
            results.append({
                'title': title,
                'summary': '',
                'cover': '',
                'url': final_url,
                'source': ''
            })

    return jsonify({'code': 0, 'msg': '', 'count': len(results), 'data': results})
