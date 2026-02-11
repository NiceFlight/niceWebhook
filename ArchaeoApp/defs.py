import pymysql
from dotenv import load_dotenv
import os


def connect_to_db() -> list:
    load_dotenv()
    conn = pymysql.connect(host=os.getenv("host"), user=os.getenv("user"), password=str(os.getenv("password")), database=os.getenv("database"))
    with conn.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute("""select `name`, `culture_type`, `era`, `rating`, `lat`, `lng`, `town`, `city` from sinica_archaeology_sites""")
        tablelist = cursor.fetchall()
    conn.close()
    return list(tablelist)


def get_cities(tablelist: list) -> list:

    return list(set(_["city"] for _ in tablelist))


def get_towns(tablelist: list, city: str) -> list:

    return list(set(_["town"] for _ in tablelist if _["city"] == city))


def get_sites(tablelist: list, city: str, town: str) -> list:

    return list(_["name"] for _ in tablelist if _["city"] == city and _["town"] == town)


def get_site_detail(tablelist: list, city: str, town: str, site: str) -> dict:

    # for _ in tablelist:
    #     if _["city"] == city and _["town"] == town and _["name"] == site:
    #         site_detail = _
    # return site_detail
    return next(_ for _ in tablelist if _["city"] == city and _["town"] == town and _["name"] == site)


# print(get_cities(connect_to_db()))
# print(get_towns(connect_to_db(), "澎湖縣"))
# print(get_sites(connect_to_db(), "澎湖縣", "白沙鄉"))
# print(get_site_detail(connect_to_db(), "澎湖縣", "白沙鄉", "赤崁-A"))


def insert_botlog(chatinstance, chatid, chattime):
    conn = pymysql.connect(host=os.getenv("host"), user=os.getenv("user"), password=str(os.getenv("password")), database=os.getenv("database"))
    with conn.cursor() as cursor:
        cursor.execute("""select 1 from botusers where chatid = %s""", (chatid,))
        result = cursor.fetchone()[0]  # type: ignore
        # print(result)
        if result == 1:
            cursor.execute("""insert into chatinstances (chatinstance, chatid, chattime) values(%s, %s, %s)""", (chatinstance, chatid, chattime))
        else:
            cursor.execute("""insert into botusers (chatid, chattime) values(%s, %s)""", (chatid, chattime))
            cursor.execute("""insert into chatinstances (chatinstance, chatid, chattime) values(%s, %s, %s)""", (chatinstance, chatid, chattime))
    conn.commit()
    conn.close()


def insert_into_tempsites(name, culturetype, lat, lng, town, city, des, addtime):
    load_dotenv()
    conn = pymysql.connect(host=os.getenv("host"), user=os.getenv("user"), password=str(os.getenv("password")), database=os.getenv("database"))
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    cursor.execute(
        """insert into temp_sites (`name`, `type`, `latitude`, `longitude`, `town`, `county`, `description`, `addtime`) values(%s, %s, %s, %s, %s, %s, %s, %s)""",
        (name, culturetype, lat, lng, town, city, des, addtime),
    )
    conn.commit()
    conn.close()
