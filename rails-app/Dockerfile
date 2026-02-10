FROM ruby:3.2-slim

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

COPY Gemfile* ./
RUN bundle install

COPY . .

CMD ["rackup", "--host", "0.0.0.0", "--port", "3000"]
