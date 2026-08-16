# frozen_string_literal: true

path = File.join(Dir.pwd, 'lib/faraday/connection.rb')
source = File.read(path)
new_parallel = <<~'NEW'.rstrip
    def in_parallel(manager = nil)
      @parallel_manager = manager || default_parallel_manager do
        warn 'Warning: `in_parallel` called but no parallel-capable adapter ' \
             'on Faraday stack'
        warn caller[2, 10].join("\n")
        nil
      end
      if @parallel_manager&.respond_to?(:execute)
        @execute_each_parallel_request = true
        yield
      else
        yield
        @parallel_manager&.run
      end
    ensure
      @execute_each_parallel_request = false
      @parallel_manager = nil
    end
NEW
parallel_pattern = /^    def in_parallel\(manager = nil\)\n.*?^    end(?=\n\n    # Sets the Hash proxy)/m
old_dispatch = '      builder.build_response(self, request)'
new_dispatch = <<~'NEW'.rstrip
      if @execute_each_parallel_request
        @parallel_manager.execute { builder.build_response(self, request) }
      else
        builder.build_response(self, request)
      end
NEW
abort 'expected parent in_parallel method not found' unless source.match?(parallel_pattern)
abort 'expected parent dispatch not found' unless source.include?(old_dispatch)
source = source.sub(parallel_pattern, new_parallel)
source = source.sub(old_dispatch, new_dispatch)
File.write(path, source)
